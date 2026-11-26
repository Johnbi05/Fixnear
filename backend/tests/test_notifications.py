import pytest
from app import create_app
from config import Config
from app.models.db import query_db, execute_db
from app.services.notification_service import create_notification, notify_status_change
import database.seed_demo_data as seed_module

@pytest.fixture
def app():
    app = create_app(Config)
    app.config['TESTING'] = True
    return app

@pytest.fixture
def client(app):
    with app.test_client() as client:
        yield client

def get_auth_token(client, email, password, role):
    res = client.post('/api/auth/login', json={
        'email': email,
        'password': password,
        'role': role
    })
    assert res.status_code == 200, f"Login failed for {email}: {res.get_json()}"
    data = res.get_json()
    return data['data']['token']

def test_unique_constraint_on_event_key(app):
    """Verify that event_key uniqueness prevents duplicate notification inserts."""
    with app.app_context():
        # Get an existing user
        user = query_db("SELECT id FROM users LIMIT 1", one=True)
        assert user is not None
        uid = user['id']

        test_key = "test_event_unique_key_001"

        # Clean up any residual test key
        execute_db("DELETE FROM notifications WHERE event_key = %s", (test_key,))

        # First insert
        id1 = create_notification(uid, "Test unique message 1", event_key=test_key)
        assert id1 is not None

        # Repeat insert with exact same event key
        id2 = create_notification(uid, "Test unique message 2 (duplicate)", event_key=test_key)
        assert id2 == id1, "Second insert with same event_key must return existing notification ID"

        # Verify in DB only 1 record exists with this event_key
        rows = query_db("SELECT * FROM notifications WHERE event_key = %s", (test_key,))
        assert len(rows) == 1
        assert rows[0]['message'] == "Test unique message 1"

        # Cleanup
        execute_db("DELETE FROM notifications WHERE event_key = %s", (test_key,))

def test_one_notification_per_status_change_per_recipient(app):
    """
    Verify that calling notify_status_change generates exactly ONE notification
    per recipient (citizen, staff, admin), and repeat calls are idempotent.
    """
    with app.app_context():
        citizen = query_db("SELECT id, email FROM users WHERE role = 'citizen' LIMIT 1", one=True)
        staff = query_db("SELECT id, email FROM users WHERE role = 'staff' LIMIT 1", one=True)
        admin = query_db("SELECT id, email FROM users WHERE role = 'admin' LIMIT 1", one=True)
        assert citizen and staff and admin

        # Create a mock complaint object
        complaint_data = {
            'id': 99998,
            'complaint_code': 'FN-2026-99998',
            'user_id': citizen['id'],
            'assigned_staff_id': staff['id'],
            'title': 'Test Drainage Overflow',
            'location_text': 'Sector 14'
        }

        # Clear any prior test notifications for this mock complaint
        execute_db("DELETE FROM notifications WHERE complaint_id = 99998")

        # 1. Trigger 'Reported' status notification
        notify_status_change(complaint_data, 'Reported')

        # Citizen should have 1 notification
        citizen_notifs = query_db(
            "SELECT * FROM notifications WHERE complaint_id = 99998 AND user_id = %s",
            (citizen['id'],)
        )
        assert len(citizen_notifs) == 1
        assert 'registered with reference ID' in citizen_notifs[0]['message']

        # Admin should have 1 notification
        admin_notifs = query_db(
            "SELECT * FROM notifications WHERE complaint_id = 99998 AND user_id = %s",
            (admin['id'],)
        )
        assert len(admin_notifs) == 1
        assert 'New complaint FN-2026-99998 submitted' in admin_notifs[0]['message']

        # Calling notify_status_change('Reported') AGAIN should NOT create duplicates
        notify_status_change(complaint_data, 'Reported')
        citizen_notifs_after = query_db(
            "SELECT * FROM notifications WHERE complaint_id = 99998 AND user_id = %s",
            (citizen['id'],)
        )
        assert len(citizen_notifs_after) == 1

        admin_notifs_after = query_db(
            "SELECT * FROM notifications WHERE complaint_id = 99998 AND user_id = %s",
            (admin['id'],)
        )
        assert len(admin_notifs_after) == 1

        # 2. Trigger 'Assigned' status notification
        notify_status_change(complaint_data, 'Assigned')

        # Citizen receives assignment notification
        citizen_assigned = query_db(
            "SELECT * FROM notifications WHERE complaint_id = 99998 AND user_id = %s AND event_key = %s",
            (citizen['id'], f"complaint:99998:Assigned:{citizen['id']}")
        )
        assert len(citizen_assigned) == 1

        # Staff receives assignment notification
        staff_assigned = query_db(
            "SELECT * FROM notifications WHERE complaint_id = 99998 AND user_id = %s AND event_key = %s",
            (staff['id'], f"complaint:99998:Assigned:{staff['id']}")
        )
        assert len(staff_assigned) == 1
        assert 'You have been assigned to resolve complaint' in staff_assigned[0]['message']

        # Repeat call to Assigned
        notify_status_change(complaint_data, 'Assigned')
        staff_assigned_repeat = query_db(
            "SELECT * FROM notifications WHERE complaint_id = 99998 AND user_id = %s AND event_key = %s",
            (staff['id'], f"complaint:99998:Assigned:{staff['id']}")
        )
        assert len(staff_assigned_repeat) == 1

        # Cleanup test rows
        execute_db("DELETE FROM notifications WHERE complaint_id = 99998")

def test_idempotent_seeder(app):
    """Verify that seed_database and re-running seed insertion produces exactly expected notifications without duplicates."""
    with app.app_context():
        # First seed run
        seed_module.seed_database()
        count1 = query_db("SELECT COUNT(*) AS cnt FROM notifications", one=True)['cnt']
        assert count1 == 20, f"Expected 20 seeded notifications, got {count1}"

        # Second seed run
        seed_module.seed_database()
        count2 = query_db("SELECT COUNT(*) AS cnt FROM notifications", one=True)['cnt']
        assert count2 == count1, f"Expected {count1} notifications on re-seed, got {count2}"

        # Re-attempting to insert an existing seeded notification via event_key check is a no-op
        existing_row = query_db("SELECT user_id, complaint_id, event_key FROM notifications LIMIT 1", one=True)
        res = create_notification(existing_row['user_id'], "Duplicate test message", complaint_id=existing_row['complaint_id'], event_key=existing_row['event_key'])
        count3 = query_db("SELECT COUNT(*) AS cnt FROM notifications", one=True)['cnt']
        assert count3 == 20, "Inserting notification with existing event_key must not increment count"

        # Verify no duplicate (user_id, complaint_id, message) groups exist
        dupe_groups = query_db(
            """
            SELECT user_id, complaint_id, message, COUNT(*) AS count
            FROM notifications
            GROUP BY user_id, complaint_id, message
            HAVING COUNT(*) > 1
            """
        )
        assert len(dupe_groups) == 0, f"Found {len(dupe_groups)} duplicate groups after seed!"

def test_notifications_api_pagination_and_unread_count(client, app):
    """
    Verify GET /api/notifications returns newest first, accurate unread count,
    proper pagination structure, and mark-read / mark-all-read updates state correctly.
    """
    with app.app_context():
        # Setup specific test notifications for user 4 (citizen)
        user = query_db("SELECT id, email FROM users WHERE role = 'citizen' LIMIT 1", one=True)
        uid = user['id']

        # Clear notifications for this test user to test clean state
        execute_db("DELETE FROM notifications WHERE user_id = %s", (uid,))

        # Add 3 notifications with timestamps
        n1 = create_notification(uid, "Notification Alpha", event_key=f"test:{uid}:1")
        n2 = create_notification(uid, "Notification Beta", event_key=f"test:{uid}:2")
        n3 = create_notification(uid, "Notification Gamma", event_key=f"test:{uid}:3")

    # Login to get token
    token = get_auth_token(client, user['email'], 'Citizen@123', 'citizen')
    headers = {'Authorization': f'Bearer {token}'}

    # Fetch notifications via API
    res = client.get('/api/notifications?page=1&per_page=2', headers=headers)
    assert res.status_code == 200
    data = res.get_json()['data']

    # Check unread count
    assert data['unread_count'] == 3
    # Check pagination metadata
    assert data['pagination']['total'] == 3
    assert data['pagination']['page'] == 1
    assert data['pagination']['per_page'] == 2
    assert data['pagination']['total_pages'] == 2

    # Check newest first: n3 should be first item
    notifs = data['notifications']
    assert len(notifs) == 2
    assert notifs[0]['id'] == n3
    assert notifs[1]['id'] == n2

    # Mark single notification as read (n3)
    res_mark = client.put(f'/api/notifications/{n3}/read', headers=headers)
    assert res_mark.status_code == 200

    # Verify unread count decremented to 2
    res_after = client.get('/api/notifications', headers=headers)
    assert res_after.get_json()['data']['unread_count'] == 2

    # Mark all as read
    res_all = client.put('/api/notifications/read-all', headers=headers)
    assert res_all.status_code == 200

    # Verify unread count is 0
    res_final = client.get('/api/notifications', headers=headers)
    assert res_final.get_json()['data']['unread_count'] == 0
