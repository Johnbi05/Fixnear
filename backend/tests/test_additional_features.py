import os
import sys
import io
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app
from config import TestConfig
from app.models.db import execute_db
from flask_jwt_extended import create_access_token

@pytest.fixture
def app():
    test_app = create_app(TestConfig)
    with test_app.app_context():
        execute_db("DELETE FROM revoked_tokens")
        execute_db("DELETE FROM notifications")
        execute_db("DELETE FROM complaint_status_history")
        execute_db("DELETE FROM complaints")
        execute_db("DELETE FROM categories")
        execute_db("DELETE FROM users")

        execute_db("INSERT INTO categories (id, name, description) VALUES (1, 'Roads', 'Potholes')")
        execute_db("INSERT INTO users (id, name, email, password_hash, role, is_active) VALUES (10, 'City Admin', 'admin@test.gov.in', 'hash', 'admin', 1)")
        execute_db("INSERT INTO users (id, name, email, password_hash, role, is_active) VALUES (20, 'Field Worker', 'staff@test.gov.in', 'hash', 'staff', 1)")
        execute_db("INSERT INTO users (id, name, email, password_hash, role, is_active) VALUES (30, 'Local Citizen', 'citizen@test.com', 'hash', 'citizen', 1)")
    yield test_app

    if os.path.exists(TestConfig.SQLITE_PATH):
        try:
            os.remove(TestConfig.SQLITE_PATH)
        except Exception:
            pass

@pytest.fixture
def client(app):
    return app.test_client()

def test_admin_analytics_summary_endpoint(client, app):
    """Admin can fetch real-time analytics for charts via /api/analytics/summary."""
    with app.app_context():
        admin_token = create_access_token(identity='10', additional_claims={'role': 'admin', 'email': 'admin@test.gov.in', 'name': 'Admin'})
    
    res = client.get('/api/analytics/summary', headers={'Authorization': f'Bearer {admin_token}'})
    assert res.status_code == 200
    data = res.get_json()['data']
    assert 'by_category' in data
    assert 'by_status' in data
    assert 'trend_7_days' in data
    assert 'average_resolution_hours' in data

def test_admin_csv_export(client, app):
    """Authorized CSV export returns text/csv format with headers."""
    with app.app_context():
        admin_token = create_access_token(identity='10', additional_claims={'role': 'admin', 'email': 'admin@test.gov.in', 'name': 'Admin'})
    
    res = client.get('/api/admin/export/csv', headers={'Authorization': f'Bearer {admin_token}'})
    assert res.status_code == 200
    assert res.mimetype == 'text/csv'
    csv_text = res.get_data(as_text=True)
    assert 'Complaint ID,Title,Category,Citizen Name' in csv_text

def test_citizen_cannot_access_admin_endpoints(client, app):
    """Citizen role is forbidden from accessing administrative analytics."""
    with app.app_context():
        cit_token = create_access_token(identity='30', additional_claims={'role': 'citizen', 'email': 'citizen@test.com', 'name': 'Citizen'})
    
    res = client.get('/api/analytics/summary', headers={'Authorization': f'Bearer {cit_token}'})
    assert res.status_code == 403

def test_admin_create_staff_and_manage_users(client, app):
    """Admin can create staff user and list/deactivate users."""
    with app.app_context():
        admin_token = create_access_token(identity='10', additional_claims={'role': 'admin', 'email': 'admin@test.gov.in', 'name': 'Admin'})

    # POST /api/staff
    create_res = client.post('/api/staff', json={
        'name': 'New Staff Engineer',
        'email': 'new.staff@test.gov.in',
        'password': 'Password@123',
        'phone': '9876543299',
        'role': 'staff'
    }, headers={'Authorization': f'Bearer {admin_token}'})
    assert create_res.status_code == 201
    staff_id = create_res.get_json()['data']['id']

    # GET /api/users
    users_res = client.get('/api/users?role=staff', headers={'Authorization': f'Bearer {admin_token}'})
    assert users_res.status_code == 200
    assert len(users_res.get_json()['data']) >= 2

    # DELETE /api/users/<id>
    del_res = client.delete(f'/api/users/{staff_id}', headers={'Authorization': f'Bearer {admin_token}'})
    assert del_res.status_code == 200

def test_notification_workflow_and_mark_read(client, app):
    """Citizen receives notifications and can mark them read."""
    with app.app_context():
        cit_token = create_access_token(identity='30', additional_claims={'role': 'citizen', 'email': 'citizen@test.com', 'name': 'Citizen'})
        execute_db("INSERT INTO notifications (id, user_id, message, is_read) VALUES (1, 30, 'Your complaint was verified by Admin.', 0)")

    # Read notification list
    res = client.get('/api/notifications', headers={'Authorization': f'Bearer {cit_token}'})
    assert res.status_code == 200
    data = res.get_json()['data']
    assert data['unread_count'] == 1
    assert len(data['notifications']) == 1

    # Mark as read
    mark_res = client.put('/api/notifications/1/read', headers={'Authorization': f'Bearer {cit_token}'})
    assert mark_res.status_code == 200

    # Verify unread count is 0
    res2 = client.get('/api/notifications', headers={'Authorization': f'Bearer {cit_token}'})
    assert res2.get_json()['data']['unread_count'] == 0

def test_file_upload_rejects_disallowed_extension(client, app):
    """Uploading executable or script files (.exe, .sh) is rejected."""
    with app.app_context():
        cit_token = create_access_token(identity='30', additional_claims={'role': 'citizen', 'email': 'citizen@test.com', 'name': 'Citizen'})

    malicious_file = (io.BytesIO(b"malicious script contents"), "exploit.sh")

    res = client.post('/api/complaints', data={
        'title': 'Test File Attack',
        'category_id': '1',
        'description': 'Trying to upload shell script payload.',
        'location_text': 'Server Directory 101',
        'image': malicious_file
    }, headers={'Authorization': f'Bearer {cit_token}'})

    assert res.status_code == 400
    assert 'Invalid file format' in res.get_json()['message']

