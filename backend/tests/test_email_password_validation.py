import pytest
import json
import re
from app import create_app
from config import Config
from app.models.db import query_db, execute_db
from app.utils.validators import (
    validate_email_address,
    validate_password_rules,
    validate_account_payload,
    EMAIL_TYPO_MAP
)

@pytest.fixture
def app():
    app = create_app(Config)
    app.config['TESTING'] = True
    app.config['BLOCK_DISPOSABLE_EMAILS'] = True
    app.config['STAFF_EMAIL_DOMAINS'] = ['fixnear.gov.in']
    app.config['ADMIN_SETUP_CODE'] = 'SUPER_SECRET_ADMIN_2026'
    yield app


@pytest.fixture
def client(app):
    return app.test_client()

# =====================================================================
# 1. Email Validator Unit Tests
# =====================================================================

def test_email_spaces_rejected(app):
    with app.app_context():
        res = validate_email_address("user name@example.com")
        assert not res["is_valid"]
        assert any("Spaces are not allowed" in err for err in res["errors"])

def test_email_missing_at_symbol(app):
    with app.app_context():
        res = validate_email_address("userexample.com")
        assert not res["is_valid"]
        assert any("Missing '@'" in err for err in res["errors"])

def test_email_consecutive_dots(app):
    with app.app_context():
        res = validate_email_address("user..name@example.com")
        assert not res["is_valid"]
        assert any("consecutive dots" in err for err in res["errors"])

def test_email_length_limits(app):
    with app.app_context():
        long_local = "a" * 65 + "@example.com"
        res = validate_email_address(long_local)
        assert not res["is_valid"]
        assert any("cannot exceed 64 characters" in err for err in res["errors"])

def test_email_typo_suggestions(app):
    with app.app_context():
        for typo, expected in EMAIL_TYPO_MAP.items():
            res = validate_email_address(f"citizen@{typo}")
            assert res["suggestion"] is not None
            assert res["suggested_email"] == f"citizen@{expected}"
            assert f"citizen@{expected}" in res["suggestion"]

def test_email_disposable_rejection(app):
    with app.app_context():
        res = validate_email_address("burner@mailinator.com")
        assert not res["is_valid"]
        assert any("Disposable email" in err for err in res["errors"])

def test_staff_email_domain_enforcement(app):
    with app.app_context():
        # Citizen allowed any valid domain
        res_cit = validate_email_address("citizen@gmail.com", role="citizen")
        assert res_cit["is_valid"]

        # Staff rejected on non-governmental domain
        res_staff = validate_email_address("staff@gmail.com", role="staff")
        assert not res_staff["is_valid"]
        assert any("authorized email domain" in err for err in res_staff["errors"])

        # Staff accepted on authorized domain
        res_gov = validate_email_address("technician@fixnear.gov.in", role="staff")
        assert res_gov["is_valid"]

def test_email_case_insensitive_uniqueness(app):
    with app.app_context():
        # amit.kumar@gmail.com is seeded
        res = validate_email_address("AMIT.KUMAR@GMAIL.COM", role="citizen", check_unique=True)
        assert not res["is_valid"]
        assert any("already registered" in err for err in res["errors"])

# =====================================================================
# 2. Password Validator Unit Tests
# =====================================================================

def test_password_length_criteria(app):
    with app.app_context():
        # Too short (< 8)
        res = validate_password_rules("Ab1!")
        assert not res["is_valid"]
        assert any("at least 8 characters" in err for err in res["errors"])

def test_password_character_composition(app):
    with app.app_context():
        # Missing uppercase
        res_no_upper = validate_password_rules("alllowercase123")
        assert not res_no_upper["is_valid"]
        assert any("capital letter" in err for err in res_no_upper["errors"])

        # Missing lowercase
        res_no_lower = validate_password_rules("ALLLUPPERCASE123")
        assert not res_no_lower["is_valid"]
        assert any("small letter" in err for err in res_no_lower["errors"])

        # Missing number
        res_no_num = validate_password_rules("AllLettersOnly")
        assert not res_no_num["is_valid"]
        assert any("number" in err for err in res_no_num["errors"])

        # Spaces in password
        res_spaces = validate_password_rules("Secure Pass 123")
        assert not res_spaces["is_valid"]
        assert any("spaces" in err for err in res_spaces["errors"])

def test_password_containing_user_name_or_email(app):
    with app.app_context():
        res_name = validate_password_rules("RameshChandra123", name="Ramesh Chandra", email="user@gmail.com")
        assert not res_name["is_valid"]
        assert any("contain your name" in err for err in res_name["errors"])

        res_email = validate_password_rules("JordansPass123", name="Alex", email="jordan@gmail.com")
        assert not res_email["is_valid"]
        assert any("contain your email username" in err for err in res_email["errors"])

def test_common_passwords_blacklist(app):
    with app.app_context():
        for common in ["Password123", "Admin123", "12345678", "qwerty123"]:
            res = validate_password_rules(common)
            assert not res["is_valid"]
            assert any("easily guessed" in err for err in res["errors"])

def test_demo_passwords_pass_rules(app):
    with app.app_context():
        # Seeding passwords must pass
        for demo in ["Admin@123", "Staff@123", "Citizen@123"]:
            res = validate_password_rules(demo)
            assert res["is_valid"], f"Demo password {demo} should be valid, errors: {res['errors']}"
            assert res["has_special"] is True

# =====================================================================
# 3. Registration & Auth Endpoints Integration Tests
# =====================================================================

def test_citizen_registration_validation(client):
    # Weak password
    res = client.post('/api/auth/register/citizen', json={
        "full_name": "Test Citizen",
        "email": "valid.citizen@example.com",
        "password": "weak",
        "confirm_password": "weak"
    })
    assert res.status_code == 400
    data = res.get_json()
    assert data["error"] == "validation_failed"
    assert "password" in data["fields"]

    # Typo suggestion returned on registration attempt
    res_typo = client.post('/api/auth/register/citizen', json={
        "full_name": "Test Citizen",
        "email": "typo.citizen@gmai.com",
        "password": "SecurePassword123",
        "confirm_password": "SecurePassword123"
    })
    data_typo = res_typo.get_json()
    assert data_typo.get("suggested_email") == "typo.citizen@gmail.com"

def test_admin_add_person_validation(client):
    # Login as admin to get token
    login_res = client.post('/api/auth/login', json={
        "email": "admin@fixnear.gov.in",
        "password": "Admin@123",
        "role": "admin"
    })
    token = login_res.get_json()["data"]["token"]

    # Try creating user with invalid password
    create_res = client.post('/api/admin/users', headers={
        "Authorization": f"Bearer {token}"
    }, json={
        "name": "New Officer",
        "email": "officer@fixnear.gov.in",
        "password": "123",
        "role": "staff"
    })
    assert create_res.status_code == 400
    data = create_res.get_json()
    assert data["error"] == "validation_failed"
    assert "password" in data["fields"]

def test_live_validate_email_endpoint(client):
    res = client.post('/api/auth/validate-email', json={
        "email": "someone@gmai.com",
        "role": "citizen"
    })
    assert res.status_code == 200
    data = res.get_json()["data"]
    assert data["suggested_email"] == "someone@gmail.com"

# =====================================================================
# 4. Public Tracker & Phone Code Recovery Tests
# =====================================================================

def test_public_track_valid_code(client):
    res = client.get('/api/complaints/track/FN-2026-00001')
    assert res.status_code == 200
    data = res.get_json()["data"]
    complaint = data.get("complaint", data)
    assert complaint["complaint_code"] == "FN-2026-00001"
    # Verify NO PII is returned
    assert "citizen_name" not in complaint
    assert "user_name" not in complaint
    assert "citizen_email" not in complaint
    assert "user_email" not in complaint
    assert "phone" not in complaint
    assert "staff_name" not in complaint

def test_public_track_tolerant_format(client):
    # Accepts lowercase and variations
    for variation in ['fn-2026-00001', 'FN-2026-1', '2026-1', '  FN-2026-00001  ']:
        res = client.get(f'/api/complaints/track/{variation.strip()}')
        assert res.status_code == 200, f"Failed on variation: {variation}"
        data = res.get_json()["data"]
        complaint = data.get("complaint", data)
        assert complaint["complaint_code"] == "FN-2026-00001"

def test_public_track_unknown_code_returns_404(client):
    res = client.get('/api/complaints/track/FN-2099-99999')
    assert res.status_code == 404
    data = res.get_json()
    assert "We could not find this code. Check it and try again." in data["message"]

def test_forgot_code_phone_lookup(client):
    # Amit Kumar has complaints and phone '+91 98765 43214'
    res = client.post('/api/complaints/public/forgot-code', json={
        "phone": "9876543214"
    })
    assert res.status_code == 200
    data = res.get_json()["data"]
    assert len(data["codes"]) > 0
    assert "FN-2026-00001" in data["codes"]
    # Check no PII in returned complaints summary
    for c in data["complaints"]:
        assert "user_name" not in c
        assert "phone" not in c
        assert "email" not in c

def test_forgot_code_unknown_phone(client):
    res = client.post('/api/complaints/public/forgot-code', json={
        "phone": "9999999999"
    })
    assert res.status_code == 200
    data = res.get_json()["data"]
    assert data["codes"] == []

# =====================================================================
# 5. Role Isolation, Registration Flows & Account Limits Tests
# =====================================================================

def test_register_each_role_and_client_role_ignored(client, app):
    """
    Test registration for Citizen, Staff, and Admin:
      - Role field sent from client is ignored and determined by endpoint.
      - Citizen gets token and is active immediately.
      - Staff is pending and requires admin approval.
      - Admin receives token when setup code matches.
    """
    with app.app_context():
        execute_db("DELETE FROM users WHERE email IN ('kavita.citizen@example.com', 'sunil.tech@fixnear.gov.in')")

    # 1. Citizen registration: client tries to request role='admin'
    res_cit = client.post('/api/auth/register/citizen', json={
        "name": "Kavita Citizen",
        "email": "kavita.citizen@example.com",
        "phone": "9876500111",
        "id_type": "aadhaar",
        "id_number": "123456789012",
        "password": "Password@123",
        "confirm_password": "Password@123",
        "role": "admin"  # Client-sent role MUST be ignored
    })
    assert res_cit.status_code == 201
    cit_data = res_cit.get_json()["data"]
    assert cit_data["user"]["role"] == "citizen"
    assert "token" in cit_data

    # 2. Staff registration: client tries to request role='admin'
    res_staff = client.post('/api/auth/register/staff', json={
        "name": "Sunil Tech",
        "email": "sunil.tech@fixnear.gov.in",
        "phone": "+91 98765 00222",
        "department": "Water & Drainage",
        "password": "Password@123",
        "confirm_password": "Password@123",
        "role": "admin"  # Client-sent role MUST be ignored
    })
    assert res_staff.status_code == 201
    staff_data = res_staff.get_json()
    assert "Request sent. The administrator must approve your account before you can sign in." in staff_data["message"]
    assert staff_data["data"]["user"]["role"] == "staff"
    assert staff_data["data"]["user"]["approval_status"] == "pending"
    assert "token" not in staff_data["data"]

def test_pending_staff_login_and_admin_approval(client, app):
    """Pending staff cannot log in until administrator approves."""
    with app.app_context():
        execute_db("DELETE FROM users WHERE email = 'manoj.pending@fixnear.gov.in'")

    # Register pending staff
    res_reg = client.post('/api/auth/register/staff', json={
        "name": "Pending Manoj",
        "email": "manoj.pending@fixnear.gov.in",
        "phone": "+91 98765 00333",
        "password": "Password@123",
        "confirm_password": "Password@123"
    })
    assert res_reg.status_code == 201
    user_id = res_reg.get_json()["data"]["user"]["id"]

    # Attempt login while pending -> must return 403
    res_login_pending = client.post('/api/auth/login', json={
        "email": "manoj.pending@fixnear.gov.in",
        "password": "Password@123",
        "role": "staff"
    })
    assert res_login_pending.status_code == 403
    assert "Your staff account is awaiting administrator approval." in res_login_pending.get_json()["message"]

    # Admin approves staff member
    admin_login = client.post('/api/auth/login', json={
        "email": "admin@fixnear.gov.in",
        "password": "Admin@123",
        "role": "admin"
    })
    admin_token = admin_login.get_json()["data"]["token"]

    approve_res = client.post(f'/api/admin/staff/{user_id}/approve', headers={
        "Authorization": f"Bearer {admin_token}"
    })
    assert approve_res.status_code == 200

    # Staff login after approval -> succeeds with token
    res_login_approved = client.post('/api/auth/login', json={
        "email": "manoj.pending@fixnear.gov.in",
        "password": "Password@123",
        "role": "staff"
    })
    assert res_login_approved.status_code == 200
    assert "token" in res_login_approved.get_json()["data"]

def test_admin_registration_setup_code_and_cap(client, app):
    """Admin registration requires valid ADMIN_SETUP_CODE and respects MAX_ADMINS limit."""
    with app.app_context():
        execute_db("DELETE FROM users WHERE email IN ('admin.nocode@fixnear.gov.in', 'admin.wrongcode@fixnear.gov.in', 'second.admin@fixnear.gov.in', 'third.admin@fixnear.gov.in')")

    # 1. Missing setup code
    res_no_code = client.post('/api/auth/register/admin', json={
        "name": "New Admin Without Code",
        "email": "admin.nocode@fixnear.gov.in",
        "password": "Password@123",
        "confirm_password": "Password@123"
    })
    assert res_no_code.status_code == 400
    assert "Admin setup code is required." in res_no_code.get_json()["message"]

    # 2. Invalid setup code
    res_wrong_code = client.post('/api/auth/register/admin', json={
        "name": "New Admin Wrong Code",
        "email": "admin.wrongcode@fixnear.gov.in",
        "password": "Password@123",
        "confirm_password": "Password@123",
        "admin_setup_code": "WRONG_CODE_XYZ"
    })
    assert res_wrong_code.status_code == 403
    assert "Invalid administrator setup code." in res_wrong_code.get_json()["message"]

    # 3. Successful admin registration with correct code (when admin_count < MAX_ADMINS)
    app.config['MAX_ADMINS'] = 2
    res_valid_admin = client.post('/api/auth/register/admin', json={
        "name": "Second Admin",
        "email": "second.admin@fixnear.gov.in",
        "password": "Password@123",
        "confirm_password": "Password@123",
        "admin_setup_code": "SUPER_SECRET_ADMIN_2026"
    })
    assert res_valid_admin.status_code == 201
    assert res_valid_admin.get_json()["data"]["user"]["role"] == "admin"

    # 4. Attempting another admin when MAX_ADMINS (2) is reached
    res_full_admin = client.post('/api/auth/register/admin', json={
        "name": "Third Admin",
        "email": "third.admin@fixnear.gov.in",
        "password": "Password@123",
        "confirm_password": "Password@123",
        "admin_setup_code": "SUPER_SECRET_ADMIN_2026"
    })
    assert res_full_admin.status_code == 409
    assert "An administrator already exists. Contact the current admin." in res_full_admin.get_json()["message"]

def test_admin_limits_api_endpoint(client):
    """Verify GET /api/admin/limits returns active counts, limits and capacities."""
    login_res = client.post('/api/auth/login', json={
        "email": "admin@fixnear.gov.in",
        "password": "Admin@123",
        "role": "admin"
    })
    token = login_res.get_json()["data"]["token"]

    res = client.get('/api/admin/limits', headers={
        "Authorization": f"Bearer {token}"
    })
    assert res.status_code == 200
    data = res.get_json()["data"]
    assert "citizens" in data
    assert "staff" in data
    assert "admins" in data
    assert "active" in data["citizens"]
    assert "max" in data["citizens"]
    assert "remaining" in data["citizens"]

