import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app
from config import TestConfig
from app.models.db import execute_db, query_db
from app.utils.security import hash_password
from app.utils.validators import validate_citizen_phone, validate_citizen_identity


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
    yield test_app
    test_db_file = TestConfig.SQLITE_PATH
    if os.path.exists(test_db_file):
        try:
            os.remove(test_db_file)
        except Exception:
            pass


@pytest.fixture
def client(app):
    return app.test_client()


def _base_citizen_payload(**overrides):
    payload = {
        'name': 'Ramesh Kumar',
        'email': 'ramesh.id@test.com',
        'phone': '9876543210',
        'id_type': 'aadhaar',
        'id_number': '123456789012',
        'password': 'Password@123',
        'confirm_password': 'Password@123',
    }
    payload.update(overrides)
    return payload


# ---------------------------------------------------------------------
# 1. Unit Tests: Phone Number Validation
# ---------------------------------------------------------------------

@pytest.mark.parametrize("phone", ['', '   ', None, '987654321', '98765432101', '98765abc10', '98765-4321', '+919876543210', '98765 43210', '98765@3210'])
def test_citizen_phone_invalid_cases(phone):
    res = validate_citizen_phone(phone)
    assert res['is_valid'] is False
    assert res['errors'] == ['Please enter a valid 10-digit mobile number.']


def test_citizen_phone_valid_10_digits():
    res = validate_citizen_phone('9876543210')
    assert res['is_valid'] is True
    assert res['normalized_phone'] == '9876543210'


# ---------------------------------------------------------------------
# 2. Unit Tests: ID Selection, Aadhaar & Voter ID Validation
# ---------------------------------------------------------------------

def test_identity_missing_id_type_rejected():
    res = validate_citizen_identity('', '123456789012')
    assert res['is_valid'] is False
    assert 'id_type' in res['fields']


def test_identity_invalid_id_type_rejected():
    res = validate_citizen_identity('passport', 'A1234567')
    assert res['is_valid'] is False
    assert 'id_type' in res['fields']


@pytest.mark.parametrize("aadhaar", ['', '   ', None, '12345678901', '1234567890123', '12345678901a', '1234 5678 9012', '1234-5678-9012'])
def test_aadhaar_invalid_cases(aadhaar):
    res = validate_citizen_identity('aadhaar', aadhaar)
    assert res['is_valid'] is False
    assert 'id_number' in res['fields']


def test_aadhaar_valid_12_digits():
    res = validate_citizen_identity('aadhaar', '123456789012')
    assert res['is_valid'] is True
    assert res['id_type'] == 'aadhaar'
    assert res['id_number'] == '123456789012'


@pytest.mark.parametrize("voter_id", ['', '   ', None, 'AB1234567', 'ABCD123456', 'ABC123456', 'ABC12345678', '123ABC4567', 'AB$1234567', 'ABC 1234567'])
def test_voter_id_invalid_cases(voter_id):
    res = validate_citizen_identity('voter_id', voter_id)
    assert res['is_valid'] is False
    assert 'id_number' in res['fields']


@pytest.mark.parametrize("voter_id", ['ABC1234567', 'abc1234567', 'AbC1234567'])
def test_voter_id_valid_normalized_uppercase(voter_id):
    res = validate_citizen_identity('voter_id', voter_id)
    assert res['is_valid'] is True
    assert res['id_type'] == 'voter_id'
    assert res['id_number'] == 'ABC1234567'


# ---------------------------------------------------------------------
# 3. API Integration Tests: Citizen Registration & Security
# ---------------------------------------------------------------------

def test_register_citizen_rejects_missing_id_type(client):
    res = client.post('/api/auth/register/citizen', json=_base_citizen_payload(id_type=''))
    assert res.status_code == 400
    data = res.get_json()
    assert data['error'] == 'validation_failed'
    assert 'id_type' in data['fields']


def test_register_citizen_rejects_empty_id_number(client):
    res = client.post('/api/auth/register/citizen', json=_base_citizen_payload(id_number=''))
    assert res.status_code == 400
    assert 'id_number' in res.get_json()['fields']


def test_register_citizen_rejects_invalid_aadhaar(client):
    for bad in ('12345678901', '1234567890123', '1234567890ab', '1234-5678-9012'):
        res = client.post('/api/auth/register/citizen', json=_base_citizen_payload(id_type='aadhaar', id_number=bad))
        assert res.status_code == 400
        assert 'id_number' in res.get_json()['fields']


def test_register_citizen_rejects_invalid_voter_id(client):
    for bad in ('AB1234567', 'ABCD1234567', 'ABC123456', 'ABC12345678', '1231234567', 'AB@1234567'):
        res = client.post('/api/auth/register/citizen', json=_base_citizen_payload(id_type='voter_id', id_number=bad))
        assert res.status_code == 400
        assert 'id_number' in res.get_json()['fields']


def test_register_citizen_rejects_invalid_phone(client):
    for bad in ('', '987654321', '98765432101', '98765abc10', '98765@3210', '+919876543210'):
        res = client.post('/api/auth/register/citizen', json=_base_citizen_payload(phone=bad))
        assert res.status_code == 400
        fields = res.get_json()['fields']
        assert fields['phone'] == ['Please enter a valid 10-digit mobile number.']


def test_register_citizen_aadhaar_secure_storage_and_no_exposure(client, app):
    raw_aadhaar = '987612345678'
    res = client.post('/api/auth/register/citizen', json=_base_citizen_payload(
        email='aadhaar.user@test.com',
        id_type='aadhaar',
        id_number=raw_aadhaar,
    ))
    assert res.status_code == 201
    body_text = res.get_data(as_text=True)
    # Full Aadhaar MUST NOT appear in API response
    assert raw_aadhaar not in body_text
    user_json = res.get_json()['data']['user']
    assert user_json['id_type'] == 'aadhaar'
    assert 'id_number' not in user_json
    assert 'id_number_hash' not in user_json
    assert user_json['phone'] == '9876543210'

    # Stored in DB as salted bcrypt hash (never plaintext)
    with app.app_context():
        row = query_db("SELECT id_type, id_number_hash, id_last4 FROM users WHERE email = %s", ('aadhaar.user@test.com',), one=True)
        assert row['id_type'] == 'aadhaar'
        assert row['id_number_hash'] is not None
        assert row['id_number_hash'] != raw_aadhaar
        assert row['id_number_hash'].startswith(('$2b$', '$2a$', '$2y$'))
        assert raw_aadhaar not in row['id_number_hash']
        assert row['id_last4'] == '5678'

    # Citizen login still works and does not leak ID number
    login_res = client.post('/api/auth/login', json={
        'email': 'aadhaar.user@test.com',
        'password': 'Password@123',
        'expected_role': 'citizen',
    })
    assert login_res.status_code == 200
    assert raw_aadhaar not in login_res.get_data(as_text=True)


def test_register_citizen_voter_id_uppercase_and_no_exposure(client, app):
    res = client.post('/api/auth/register/citizen', json=_base_citizen_payload(
        email='voter.user@test.com',
        phone='9123456789',
        id_type='voter_id',
        id_number='abc1234567',
    ))
    assert res.status_code == 201
    body_text = res.get_data(as_text=True)
    assert 'ABC1234567' not in body_text
    assert 'abc1234567' not in body_text
    user_json = res.get_json()['data']['user']
    assert user_json['id_type'] == 'voter_id'
    assert 'id_number_hash' not in user_json

    with app.app_context():
        row = query_db("SELECT id_type, id_number_hash, id_last4 FROM users WHERE email = %s", ('voter.user@test.com',), one=True)
        assert row['id_type'] == 'voter_id'
        assert row['id_number_hash'].startswith(('$2b$', '$2a$', '$2y$'))
        assert row['id_last4'] == '4567'


def test_existing_citizen_without_id_can_still_login(client, app):
    """Existing citizen records with NULL id_type / id_number_hash continue to work."""
    with app.app_context():
        execute_db(
            "INSERT INTO users (name, email, password_hash, phone, role, approval_status, is_active) "
            "VALUES ('Legacy Citizen', 'legacy@test.com', %s, '+91 98765 43210', 'citizen', 'approved', 1)",
            (hash_password('Citizen@123'),)
        )
    res = client.post('/api/auth/login', json={
        'email': 'legacy@test.com',
        'password': 'Citizen@123',
        'expected_role': 'citizen',
    })
    assert res.status_code == 200
    assert res.get_json()['data']['user']['role'] == 'citizen'


def test_staff_and_admin_registration_do_not_require_id(client, app):
    """Staff and Admin registration remain completely unchanged."""
    from app.routes.auth_routes import _admin_setup_attempts
    _admin_setup_attempts.clear()

    res_staff = client.post('/api/auth/register/staff', json={
        'name': 'Staff Tester',
        'email': 'staff.noid@fixnear.gov.in',
        'phone': '+91 98765 00123',
        'department': 'Roads & Streetlights',
        'password': 'Password@123',
        'confirm_password': 'Password@123',
    })
    assert res_staff.status_code == 201
    assert res_staff.get_json()['data']['user']['role'] == 'staff'

    res_admin = client.post('/api/auth/register/admin', json={
        'name': 'Admin Tester',
        'email': 'admin.noid@fixnear.gov.in',
        'password': 'Password@123',
        'confirm_password': 'Password@123',
        'admin_setup_code': 'TEST-ADMIN-SETUP-CODE-2026',
    })
    assert res_admin.status_code == 201
    assert res_admin.get_json()['data']['user']['role'] == 'admin'
