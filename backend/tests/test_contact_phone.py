import pytest
import re
from app import create_app
from config import Config
from app.utils.validators import validate_contact_phone
from app.models.db import query_db, execute_db

@pytest.fixture
def app():
    application = create_app(Config)
    application.config['TESTING'] = True
    return application

@pytest.fixture
def client(app):
    with app.test_client() as c:
        yield c

def get_cat_id(app):
    with app.app_context():
        row = query_db("SELECT id FROM categories LIMIT 1", one=True)
        return row['id']

# ==============================================================================
# 1. Unit Tests for Phone Number Validation & Normalization
# ==============================================================================

def test_validate_contact_phone_valid_formats():
    test_cases = [
        ("9876543214", "+919876543214"),
        ("+91 98765 43214", "+919876543214"),
        ("09876543214", "+919876543214"),
        ("+919876543214", "+919876543214"),
        ("98765-43214", "+919876543214"),
        ("6123456789", "+916123456789"),
        ("7123456789", "+917123456789"),
        ("8123456789", "+918123456789"),
    ]
    for raw, expected in test_cases:
        res = validate_contact_phone(raw, is_required=True)
        assert res['is_valid'] is True, f"Failed for {raw}: {res['errors']}"
        assert res['normalized_phone'] == expected
        assert len(res['errors']) == 0

def test_validate_contact_phone_rejects_letters_and_symbols():
    invalid_cases = [
        "98765abcde",
        "987654321@",
        "+91 98765-CALL",
        "phone12345",
    ]
    for raw in invalid_cases:
        res = validate_contact_phone(raw)
        assert res['is_valid'] is False
        assert len(res['errors']) > 0

def test_validate_contact_phone_rejects_wrong_lengths():
    invalid_lengths = [
        "98765",          # 5 digits
        "987654321",      # 9 digits
        "9876543210123",  # 13 digits
    ]
    for raw in invalid_lengths:
        res = validate_contact_phone(raw)
        assert res['is_valid'] is False
        assert any("10-digit" in err for err in res['errors'])

def test_validate_contact_phone_rejects_invalid_starting_digit():
    # Indian mobile numbers must start with 6, 7, 8, or 9
    invalid_starts = [
        "1876543210",
        "2876543210",
        "3876543210",
        "4876543210",
        "5876543210",
    ]
    for raw in invalid_starts:
        res = validate_contact_phone(raw)
        assert res['is_valid'] is False
        assert any("6, 7, 8, or 9" in err for err in res['errors'])

def test_validate_contact_phone_rejects_obvious_fakes():
    fakes = [
        "0000000000",
        "1234567890",
        "9999999999",
        "8888888888",
        "7777777777",
        "6666666666",
    ]
    for raw in fakes:
        res = validate_contact_phone(raw)
        assert res['is_valid'] is False
        assert len(res['errors']) > 0

def test_validate_contact_phone_requirement_toggle():
    # When not required, empty or None is valid
    res_empty = validate_contact_phone("", is_required=False)
    assert res_empty['is_valid'] is True
    assert res_empty['normalized_phone'] is None

    res_none = validate_contact_phone(None, is_required=False)
    assert res_none['is_valid'] is True
    assert res_none['normalized_phone'] is None

    # When required (e.g. for guest), empty or None is rejected
    res_req_empty = validate_contact_phone("", is_required=True)
    assert res_req_empty['is_valid'] is False
    assert any("required" in err for err in res_req_empty['errors'])

# ==============================================================================
# 2. Integration Tests: Complaint Submission (Guest & Citizen)
# ==============================================================================

def test_guest_submission_requires_phone(client, app):
    cat_id = get_cat_id(app)
    payload = {
        "title": "Guest Street Water Pipeline Leakage",
        "category_id": cat_id,
        "description": "Massive water pipe leakage flooding road for 2 days.",
        "location_text": "Opposite Main Bus Stand, Ward 4",
        "landmark": "Near Blue Water Overhead Tank",
        "call_consent": True
    }
    # Submit without phone as guest (no JWT)
    res = client.post('/api/complaints', json=payload)
    assert res.status_code == 400
    data = res.get_json()
    assert data['error'] == 'validation_failed'
    assert 'contact_phone' in data.get('fields', {})

def test_guest_submission_rejects_fake_phone(client, app):
    cat_id = get_cat_id(app)
    payload = {
        "title": "Guest Street Water Pipeline Leakage",
        "category_id": cat_id,
        "description": "Massive water pipe leakage flooding road for 2 days.",
        "location_text": "Opposite Main Bus Stand, Ward 4",
        "landmark": "Near Blue Water Overhead Tank",
        "contact_phone": "9999999999", # Obvious fake repeated digits
        "call_consent": True
    }
    res = client.post('/api/complaints', json=payload)
    assert res.status_code == 400
    data = res.get_json()
    assert data['error'] == 'validation_failed'
    assert 'contact_phone' in data.get('fields', {})

def test_guest_submission_success(client, app):
    cat_id = get_cat_id(app)
    payload = {
        "title": "Broken Drain Slab Near Public School",
        "category_id": cat_id,
        "description": "Concrete drain slab broken, open 2 foot hole dangerous to children.",
        "location_text": "School Road, Cross 5, Bangalore",
        "landmark": "Directly outside St. Mary School Main Gate",
        "contact_phone": "+91 98765 43214",
        "call_consent": True
    }
    res = client.post('/api/complaints', json=payload)
    assert res.status_code == 201
    data = res.get_json()
    assert data['success'] is True
    created = data['data']
    assert created['complaint_code'].startswith("FN-")
    assert created['contact_phone'] == "+919876543214"
    assert created['call_consent'] == 1
    assert created['landmark'] == "Directly outside St. Mary School Main Gate"

def test_citizen_submission_with_contact_phone(client, app):
    cat_id = get_cat_id(app)
    # Login as citizen
    login_res = client.post('/api/auth/login', json={
        "email": "amit.kumar@gmail.com",
        "password": "Citizen@123"
    })
    assert login_res.status_code == 200
    token = login_res.get_json()['data']['token']
    headers = {"Authorization": f"Bearer {token}"}

    payload = {
        "title": "Flickering Streetlight Near Apartment Crossing",
        "category_id": cat_id,
        "description": "Streetlight LED flickers continuously all night causing vision issues.",
        "location_text": "Green Meadows Drive, Sarjapur",
        "landmark": "Beside Apartment Visitor Security Booth",
        "contact_phone": "9876543214",
        "call_consent": True
    }
    res = client.post('/api/complaints', json=payload, headers=headers)
    assert res.status_code == 201
    created = res.get_json()['data']
    assert created['contact_phone'] == "+919876543214"
    assert created['call_consent'] == 1
    assert created['landmark'] == "Beside Apartment Visitor Security Booth"

# ==============================================================================
# 3. Privacy & Role Access Control Tests
# ==============================================================================

def test_public_endpoints_never_leak_phone(client):
    # Lookup FN-2026-00001 via public tracker
    res = client.get('/api/complaints/track/FN-2026-00001')
    assert res.status_code == 200
    data = res.get_json()['data']
    assert 'contact_phone' not in data
    assert 'call_consent' not in data
    assert 'citizen_phone' not in data
    assert 'citizen_email' not in data

    # Lookup recent resolved complaints
    res_recent = client.get('/api/complaints/public/recent')
    assert res_recent.status_code == 200
    for item in res_recent.get_json()['data']:
        assert 'contact_phone' not in item
        assert 'call_consent' not in item

def test_assigned_staff_visibility_and_masking(client):
    # 1. Staff Vikram Verma is assigned to FN-2026-00001 (status: Closed)
    # Login as Vikram Verma
    staff_login = client.post('/api/auth/login', json={
        "email": "vikram.roads@fixnear.gov.in",
        "password": "Staff@123"
    })
    assert staff_login.status_code == 200
    staff_token = staff_login.get_json()['data']['token']
    staff_headers = {"Authorization": f"Bearer {staff_token}"}

    # FN-2026-00001 is Closed -> contact_phone should be MASKED for staff
    res = client.get('/api/complaints/FN-2026-00001', headers=staff_headers)
    assert res.status_code == 200
    complaint = res.get_json()['data']['complaint']
    assert complaint['contact_phone'] is not None
    assert '*****' in complaint['contact_phone']
    assert complaint['contact_phone'].startswith("+91 98765")

    # 2. Login as Admin -> should see full UNMASKED number even when Closed
    admin_login = client.post('/api/auth/login', json={
        "email": "admin@fixnear.gov.in",
        "password": "Admin@123"
    })
    admin_token = admin_login.get_json()['data']['token']
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    res_admin = client.get('/api/complaints/FN-2026-00001', headers=admin_headers)
    assert res_admin.status_code == 200
    admin_complaint = res_admin.get_json()['data']['complaint']
    assert admin_complaint['contact_phone'] == "+919876543214"

def test_consent_false_hides_phone_from_staff(client, app):
    # In seed data, FN-2026-00006 has call_consent = 0
    # Let's assign FN-2026-00006 to Vikram Verma temporarily
    with app.app_context():
        c6 = query_db("SELECT id, status FROM complaints WHERE complaint_code = 'FN-2026-00006'", one=True)
        staff_vikram = query_db("SELECT id FROM users WHERE email = 'vikram.roads@fixnear.gov.in'", one=True)
        execute_db("UPDATE complaints SET assigned_staff_id = %s, status = 'Assigned' WHERE id = %s", (staff_vikram['id'], c6['id']))
        c6_id = c6['id']

    # Staff views complaint
    staff_login = client.post('/api/auth/login', json={
        "email": "vikram.roads@fixnear.gov.in",
        "password": "Staff@123"
    })
    staff_token = staff_login.get_json()['data']['token']
    staff_headers = {"Authorization": f"Bearer {staff_token}"}

    res = client.get(f"/api/complaints/{c6_id}", headers=staff_headers)
    assert res.status_code == 200
    complaint = res.get_json()['data']['complaint']
    # Because call_consent is 0, contact_phone must be None for staff!
    assert complaint.get('contact_phone') is None
    assert complaint.get('call_consent') is False

def test_unassigned_staff_access_denied(client):
    # Staff Priya Patel is NOT assigned to FN-2026-00001 (assigned to Vikram)
    priya_login = client.post('/api/auth/login', json={
        "email": "priya.patel@fixnear.gov.in",
        "password": "Staff@123"
    })
    priya_token = priya_login.get_json()['data']['token']
    priya_headers = {"Authorization": f"Bearer {priya_token}"}

    res = client.get('/api/complaints/FN-2026-00001', headers=priya_headers)
    assert res.status_code == 403

# ==============================================================================
# 4. Call Note Recording Tests
# ==============================================================================

def test_call_note_recording(client, app):
    # Staff Vikram Verma records a call note on assigned complaint FN-2026-00008 (In Progress)
    with app.app_context():
        c8 = query_db("SELECT id FROM complaints WHERE complaint_code = 'FN-2026-00008'", one=True)
        c8_id = c8['id']

    staff_login = client.post('/api/auth/login', json={
        "email": "vikram.roads@fixnear.gov.in",
        "password": "Staff@123"
    })
    staff_token = staff_login.get_json()['data']['token']
    staff_headers = {"Authorization": f"Bearer {staff_token}"}

    res = client.post(f"/api/complaints/{c8_id}/call-note", json={
        "call_note": "Spoke to reporter: exact landmark is behind Shiva Temple gate."
    }, headers=staff_headers)

    assert res.status_code == 201
    data = res.get_json()
    assert data['success'] is True

    # Verify history entry exists
    with app.app_context():
        history = query_db(
            "SELECT remarks FROM complaint_status_history WHERE complaint_id = %s ORDER BY id DESC LIMIT 1",
            (c8_id,),
            one=True
        )
    assert "[Call Note]" in history['remarks']
    assert "behind Shiva Temple gate" in history['remarks']

    # Verify public tracker NEVER leaks this call note
    track_res = client.get('/api/complaints/track/FN-2026-00008')
    assert track_res.status_code == 200
    timeline = track_res.get_json()['data']['timeline']
    for entry in timeline:
        assert "[Call Note]" not in entry.get('remark', '')
        assert "behind Shiva Temple gate" not in entry.get('remark', '')

