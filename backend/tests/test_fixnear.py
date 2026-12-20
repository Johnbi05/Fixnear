import os
import sys
import pytest

# Ensure backend root is on PYTHONPATH
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import create_app
from config import TestConfig
from app.models.db import get_db, execute_db

@pytest.fixture
def app():
    """Create a clean application instance with an isolated test SQLite database."""
    test_app = create_app(TestConfig)
    
    with test_app.app_context():
        # Clear database and initialize base categories
        execute_db("DELETE FROM revoked_tokens")
        execute_db("DELETE FROM notifications")
        execute_db("DELETE FROM complaint_status_history")
        execute_db("DELETE FROM complaints")
        execute_db("DELETE FROM categories")
        execute_db("DELETE FROM users")

        execute_db("INSERT INTO categories (id, name, description) VALUES (1, 'Roads', 'Potholes and broken asphalt')")
        execute_db("INSERT INTO categories (id, name, description) VALUES (2, 'Streetlights', 'Dark or damaged lamps')")

    yield test_app

    # Teardown test database file
    test_db_file = TestConfig.SQLITE_PATH
    if os.path.exists(test_db_file):
        try:
            os.remove(test_db_file)
        except Exception:
            pass

@pytest.fixture
def client(app):
    return app.test_client()

# ---------------------------------------------------------------------
# 1. Authentication & Security Tests
# ---------------------------------------------------------------------

def test_citizen_registration_success(client):
    """Citizen can successfully register with valid details."""
    res = client.post('/api/auth/register', json={
        'name': 'Test Citizen A',
        'email': 'citizen.a@test.com',
        'phone': '9876543210',
        'id_type': 'aadhaar',
        'id_number': '123456789012',
        'password': 'Password@123'
    })
    assert res.status_code == 201
    data = res.get_json()
    assert data['success'] is True
    assert 'token' in data['data']
    assert data['data']['user']['role'] == 'citizen'
    assert data['data']['user']['email'] == 'citizen.a@test.com'

def test_public_registration_cannot_spoof_admin_or_staff(client):
    """Public registration MUST ignore any role supplied in request and enforce 'citizen'."""
    res = client.post('/api/auth/register', json={
        'name': 'Hacker Impersonator',
        'email': 'hacker@test.com',
        'phone': '9876543211',
        'id_type': 'voter_id',
        'id_number': 'ABC1234567',
        'password': 'Password@123',
        'role': 'admin' # Attempting privilege escalation
    })
    assert res.status_code == 201
    data = res.get_json()
    assert data['data']['user']['role'] == 'citizen'

def test_duplicate_email_registration_rejected(client):
    """Cannot register multiple accounts with the same email."""
    client.post('/api/auth/register', json={
        'name': 'Original User',
        'email': 'duplicate@test.com',
        'phone': '9876543212',
        'id_type': 'aadhaar',
        'id_number': '123456789012',
        'password': 'Password@123'
    })
    res = client.post('/api/auth/register', json={
        'name': 'Duplicate User',
        'email': 'duplicate@test.com',
        'phone': '9876543212',
        'id_type': 'aadhaar',
        'id_number': '123456789012',
        'password': 'Password@123'
    })
    assert res.status_code in (400, 409)
    assert res.get_json()['success'] is False

def test_invalid_login_credentials(client):
    """Login fails on incorrect password."""
    client.post('/api/auth/register', json={
        'name': 'Valid User',
        'email': 'valid@test.com',
        'phone': '9876543213',
        'id_type': 'aadhaar',
        'id_number': '123456789012',
        'password': 'CorrectPassword1'
    })
    res = client.post('/api/auth/login', json={
        'email': 'valid@test.com',
        'password': 'WrongPassword99'
    })
    assert res.status_code == 401
    assert res.get_json()['success'] is False

def test_auth_me_endpoint(client):
    """GET /api/auth/me returns current authenticated user profile."""
    reg = client.post('/api/auth/register', json={
        'name': 'Me Profile User',
        'email': 'me.user@test.com',
        'phone': '9876543214',
        'id_type': 'aadhaar',
        'id_number': '123456789012',
        'password': 'Password@123'
    })
    token = reg.get_json()['data']['token']
    res = client.get('/api/auth/me', headers={'Authorization': f'Bearer {token}'})
    assert res.status_code == 200
    user_data = res.get_json()['data']['user']
    assert user_data['email'] == 'me.user@test.com'
    assert user_data['name'] == 'Me Profile User'

def test_token_revocation_on_logout(client):
    """Logging out adds token to blocklist and revokes access immediately."""
    reg = client.post('/api/auth/register', json={
        'name': 'Logout User',
        'email': 'logout@test.com',
        'phone': '9876543215',
        'id_type': 'aadhaar',
        'id_number': '123456789012',
        'password': 'Password@123'
    })
    token = reg.get_json()['data']['token']

    headers = {'Authorization': f'Bearer {token}'}
    p1 = client.get('/api/auth/profile', headers=headers)
    assert p1.status_code == 200

    logout_res = client.post('/api/auth/logout', headers=headers)
    assert logout_res.status_code == 200

    p2 = client.get('/api/auth/profile', headers=headers)
    assert p2.status_code == 401

# ---------------------------------------------------------------------
# 2. Complaint Submission & Citizen Account Isolation Tests
# ---------------------------------------------------------------------

def test_complaint_submission_and_human_readable_code(client):
    """Citizen can submit a complaint and receives unique FN-YYYY-XXXXX code."""
    reg = client.post('/api/auth/register', json={
        'name': 'Reporting Citizen',
        'email': 'reporter@test.com',
        'phone': '9876543216',
        'id_type': 'aadhaar',
        'id_number': '123456789012',
        'password': 'Password@123'
    })
    token = reg.get_json()['data']['token']
    headers = {'Authorization': f'Bearer {token}'}

    res = client.post('/api/complaints', data={
        'title': 'Severe Pothole on Market Road',
        'category_id': '1',
        'description': 'A very large asphalt pothole near the bus stand causing scooter accidents.',
        'location_text': 'Bus Stand Road, Ward 12',
        'latitude': '12.9716',
        'longitude': '77.5946'
    }, headers=headers)

    assert res.status_code == 201
    comp = res.get_json()['data']
    assert comp['complaint_code'].startswith('FN-')
    assert comp['status'] == 'Reported'
    assert comp['priority'] == 'medium'

def test_citizen_account_isolation(client):
    """Citizen B CANNOT view Citizen A's complaints."""
    reg_a = client.post('/api/auth/register', json={
        'name': 'Citizen Alpha',
        'email': 'alpha@test.com',
        'phone': '9876543217',
        'id_type': 'aadhaar',
        'id_number': '123456789012',
        'password': 'Password@123'
    })
    token_a = reg_a.get_json()['data']['token']

    reg_b = client.post('/api/auth/register', json={
        'name': 'Citizen Beta',
        'email': 'beta@test.com',
        'phone': '9876543218',
        'id_type': 'voter_id',
        'id_number': 'ABC1234567',
        'password': 'Password@123'
    })
    token_b = reg_b.get_json()['data']['token']

    # Citizen A submits complaint
    res_a = client.post('/api/complaints', data={
        'title': 'Alpha Private Complaint',
        'category_id': '1',
        'description': 'Private water pipe burst inside lane.',
        'location_text': 'Alpha Street No 1'
    }, headers={'Authorization': f'Bearer {token_a}'})
    comp_a_id = res_a.get_json()['data']['id']

    # Citizen B attempts to access Citizen A's complaint detail
    res_b = client.get(f'/api/complaints/{comp_a_id}', headers={'Authorization': f'Bearer {token_b}'})
    assert res_b.status_code == 403

    # Citizen B lists complaints; Citizen A's complaint must NOT appear in the list
    list_b = client.get('/api/complaints', headers={'Authorization': f'Bearer {token_b}'})
    b_complaints = list_b.get_json()['data']['complaints']
    assert len(b_complaints) == 0

    # GET /api/complaints/my also verifies isolation
    my_b = client.get('/api/complaints/my', headers={'Authorization': f'Bearer {token_b}'})
    assert my_b.status_code == 200
    assert len(my_b.get_json()['data']['complaints']) == 0

# ---------------------------------------------------------------------
# 3. Duplicate Detection Logic Tests
# ---------------------------------------------------------------------

def test_duplicate_detection_warns_on_similar_complaint(client):
    """System detects duplicate complaint when category, location, and description overlap."""
    reg = client.post('/api/auth/register', json={
        'name': 'Citizen User',
        'email': 'duplicate.check@test.com',
        'phone': '9876543219',
        'id_type': 'aadhaar',
        'id_number': '123456789012',
        'password': 'Password@123'
    })
    token = reg.get_json()['data']['token']
    headers = {'Authorization': f'Bearer {token}'}

    # Submit first complaint
    c_res = client.post('/api/complaints', data={
        'title': 'Huge Pothole Near City Library',
        'category_id': '1',
        'description': 'Large crater on Library Main Road, Indiranagar.',
        'location_text': 'Library Main Road, Indiranagar'
    }, headers=headers)
    assert c_res.status_code == 201

    # Check duplicate with similar query
    dup_res = client.post('/api/complaints/check-duplicate', json={
        'category_id': 1,
        'title': 'Deep Pothole Near Indiranagar City Library',
        'description': 'Crater on Library road Indiranagar very bad for bikes.',
        'address': 'Near City Library Main Road Indiranagar'
    }, headers=headers)

    assert dup_res.status_code == 200
    dup_data = dup_res.get_json()['data']
    assert dup_data['has_potential_duplicates'] is True
    assert len(dup_data['candidates']) > 0
    assert dup_data['candidates'][0]['similarity_score'] >= 0.50

# ---------------------------------------------------------------------
# 4. Workflow Lifecycle & RBAC Tests
# ---------------------------------------------------------------------

def test_full_complaint_lifecycle(client, app):
    """
    Verify complete lifecycle:
    Reported -> Verified (Admin) -> Assigned (Admin to Staff) -> In Progress (Staff) -> Resolved (Staff) -> Closed (Admin)
    """
    with app.app_context():
        execute_db("""
            INSERT INTO users (id, name, email, password_hash, role, is_active)
            VALUES (901, 'Test Administrator', 'admin@test.gov.in', 'dummy', 'admin', 1)
        """)
        execute_db("""
            INSERT INTO users (id, name, email, password_hash, role, is_active)
            VALUES (902, 'Test Field Staff', 'staff@test.gov.in', 'dummy', 'staff', 1)
        """)

    reg_cit = client.post('/api/auth/register', json={
        'name': 'Citizen Workflow Tester',
        'email': 'workflow.citizen@test.com',
        'phone': '9876543220',
        'id_type': 'aadhaar',
        'id_number': '123456789012',
        'password': 'Password@123'
    })
    cit_token = reg_cit.get_json()['data']['token']

    from flask_jwt_extended import create_access_token
    with app.app_context():
        admin_token = create_access_token(identity='901', additional_claims={'role': 'admin', 'email': 'admin@test.gov.in', 'name': 'Admin'})
        staff_token = create_access_token(identity='902', additional_claims={'role': 'staff', 'email': 'staff@test.gov.in', 'name': 'Staff'})

    # Step 1: Citizen logs complaint
    c_res = client.post('/api/complaints', data={
        'title': 'Broken Asphalt Surface',
        'category_id': '1',
        'description': 'Asphalt road damaged near crossroads.',
        'location_text': 'Crossroad 5, Indiranagar'
    }, headers={'Authorization': f'Bearer {cit_token}'})
    assert c_res.status_code == 201
    cid = c_res.get_json()['data']['id']

    # Step 2: Admin verifies complaint (using PUT)
    v_res = client.put(f'/api/complaints/{cid}/verify', json={
        'remarks': 'Site inspected on satellite feed and confirmed genuine.'
    }, headers={'Authorization': f'Bearer {admin_token}'})
    assert v_res.status_code == 200

    # Step 3: Admin assigns to Staff (using PUT)
    a_res = client.put(f'/api/complaints/{cid}/assign', json={
        'staff_id': 902,
        'priority': 'urgent',
        'notes': 'Mobilize asphalt patching crew by tomorrow morning.'
    }, headers={'Authorization': f'Bearer {admin_token}'})
    assert a_res.status_code == 200

    # Step 4: Staff checks assigned list via GET /api/staff/complaints
    staff_list_res = client.get('/api/staff/complaints', headers={'Authorization': f'Bearer {staff_token}'})
    assert staff_list_res.status_code == 200
    assert len(staff_list_res.get_json()['data']['complaints']) == 1

    # Step 5: Staff marks In Progress (using PUT)
    ip_res = client.put(f'/api/complaints/{cid}/status', json={
        'status': 'In Progress',
        'remarks': 'Machinery and bitumen delivered on-site.'
    }, headers={'Authorization': f'Bearer {staff_token}'})
    assert ip_res.status_code == 200

    # Step 6: Staff marks Resolved with remarks (using PUT)
    r_res = client.put(f'/api/complaints/{cid}/status', json={
        'status': 'Resolved',
        'remarks': 'Asphalt re-laid and steamrolled flat. Road opened to traffic.'
    }, headers={'Authorization': f'Bearer {staff_token}'})
    assert r_res.status_code == 200

    # Step 7: Admin closes complaint (using PUT)
    cl_res = client.put(f'/api/complaints/{cid}/close', json={
        'remarks': 'Citizen confirmed satisfaction; officially closed.'
    }, headers={'Authorization': f'Bearer {admin_token}'})
    assert cl_res.status_code == 200

    # Verify final audit log
    detail = client.get(f'/api/complaints/{cid}', headers={'Authorization': f'Bearer {admin_token}'})
    comp_data = detail.get_json()['data']
    assert comp_data['complaint']['status'] == 'Closed'
    history = comp_data['history']
    assert len(history) == 6 # Reported -> Verified -> Assigned -> In Progress -> Resolved -> Closed

# ---------------------------------------------------------------------
# 8. Demo Account Logins, RBAC Enforcement & Staff Scope Tests
# ---------------------------------------------------------------------

from app.utils.security import hash_password

def setup_demo_accounts_in_db():
    users = [
        ("Super Admin", "admin@fixnear.gov.in", hash_password("Admin@123"), "admin", 1),
        ("Vikram Verma", "vikram.roads@fixnear.gov.in", hash_password("Staff@123"), "staff", 1),
        ("Rajesh Sharma", "rajesh.sharma@fixnear.gov.in", hash_password("Staff@123"), "staff", 1),
        ("Priya Patel", "priya.patel@fixnear.gov.in", hash_password("Staff@123"), "staff", 1),
        ("Amit Kumar", "amit.kumar@gmail.com", hash_password("Citizen@123"), "citizen", 1),
        ("Sneha Reddy", "sneha.reddy@gmail.com", hash_password("Citizen@123"), "citizen", 1),
        ("Deactivated Citizen", "deactivated@fixnear.gov.in", hash_password("Citizen@123"), "citizen", 0),
    ]
    for name, email, hpw, role, is_active in users:
        execute_db(
            "INSERT INTO users (name, email, password_hash, role, is_active, created_at) VALUES (%s, %s, %s, %s, %s, NOW())",
            (name, email, hpw, role, is_active)
        )

def test_seeded_demo_accounts_login_and_me(app, client):
    """Each seeded demo account can log in with documented credentials and expected role, and /auth/me returns valid profile."""
    with app.app_context():
        setup_demo_accounts_in_db()

    accounts_to_test = [
        ('admin@fixnear.gov.in', 'Admin@123', 'admin'),
        ('vikram.roads@fixnear.gov.in', 'Staff@123', 'staff'),
        ('rajesh.sharma@fixnear.gov.in', 'Staff@123', 'staff'),
        ('amit.kumar@gmail.com', 'Citizen@123', 'citizen'),
    ]

    for email, password, role in accounts_to_test:
        # Case-insensitive login test with expected_role
        res = client.post('/api/auth/login', json={
            'email': email.upper(), # Test case-insensitivity
            'password': password,
            'expected_role': role
        })
        assert res.status_code == 200, f"Failed login for {email}: {res.get_json()}"
        data = res.get_json()
        assert data['success'] is True
        token = data['data']['token']
        assert data['data']['user']['role'] == role

        # Verify /api/auth/me works with that token
        me_res = client.get('/api/auth/me', headers={'Authorization': f'Bearer {token}'})
        assert me_res.status_code == 200
        me_data = me_res.get_json()
        assert me_data['success'] is True
        assert me_data['data']['user']['email'] == email.lower()
        assert me_data['data']['user']['role'] == role

def test_login_role_mismatch_returns_403(app, client):
    """Attempting to sign in with a different role than the account's registered role returns 403."""
    with app.app_context():
        setup_demo_accounts_in_db()

    # Citizen trying to sign in as staff
    res = client.post('/api/auth/login', json={
        'email': 'amit.kumar@gmail.com',
        'password': 'Citizen@123',
        'expected_role': 'staff'
    })
    assert res.status_code == 403
    data = res.get_json()
    assert data['success'] is False
    assert "Access forbidden: You cannot sign in as 'Staff'" in data['message']

    # Staff trying to sign in as citizen
    res2 = client.post('/api/auth/login', json={
        'email': 'vikram.roads@fixnear.gov.in',
        'password': 'Staff@123',
        'expected_role': 'citizen'
    })
    assert res2.status_code == 403
    assert "Access forbidden: You cannot sign in as 'Citizen'" in res2.get_json()['message']

def test_login_deactivated_account_returns_distinct_message(app, client):
    """Deactivated account login returns 403 with distinct message."""
    with app.app_context():
        setup_demo_accounts_in_db()

    res = client.post('/api/auth/login', json={
        'email': 'deactivated@fixnear.gov.in',
        'password': 'Citizen@123',
        'expected_role': 'citizen'
    })
    assert res.status_code == 403
    data = res.get_json()
    assert data['success'] is False
    assert "Account is deactivated. Please contact municipal administration." in data['message']

def test_staff_dashboard_assigned_complaints(app, client):
    """Staff can query assigned complaints via GET /api/staff/complaints, unauthorized roles are rejected."""
    with app.app_context():
        setup_demo_accounts_in_db()
        # Create complaints assigned to vikram (staff) and rajesh (staff)
        u_cit = client.post('/api/auth/login', json={'email': 'amit.kumar@gmail.com', 'password': 'Citizen@123', 'expected_role': 'citizen'}).get_json()['data']['user']
        u_vikram = client.post('/api/auth/login', json={'email': 'vikram.roads@fixnear.gov.in', 'password': 'Staff@123', 'expected_role': 'staff'}).get_json()['data']
        u_rajesh = client.post('/api/auth/login', json={'email': 'rajesh.sharma@fixnear.gov.in', 'password': 'Staff@123', 'expected_role': 'staff'}).get_json()['data']

        vikram_id = u_vikram['user']['id']
        rajesh_id = u_rajesh['user']['id']

        execute_db("""
            INSERT INTO complaints (complaint_code, user_id, category_id, title, description, location_text, priority, status, assigned_staff_id, created_at, updated_at)
            VALUES ('FN-TEST-001', %s, 1, 'Pothole on 100ft road', 'Deep crater', 'Indiranagar', 'high', 'Assigned', %s, NOW(), NOW())
        """, (u_cit['id'], vikram_id))

        execute_db("""
            INSERT INTO complaints (complaint_code, user_id, category_id, title, description, location_text, priority, status, assigned_staff_id, created_at, updated_at)
            VALUES ('FN-TEST-002', %s, 1, 'Streetlight broken', 'Lamp dark', 'Koramangala', 'low', 'Assigned', %s, NOW(), NOW())
        """, (u_cit['id'], rajesh_id))

    vikram_token = u_vikram['token']
    cit_token = client.post('/api/auth/login', json={'email': 'amit.kumar@gmail.com', 'password': 'Citizen@123', 'expected_role': 'citizen'}).get_json()['data']['token']

    # 1. Staff Vikram gets only their assigned complaint
    res = client.get('/api/staff/complaints', headers={'Authorization': f'Bearer {vikram_token}'})
    assert res.status_code == 200
    complaints = res.get_json()['data']['complaints']
    assert len(complaints) == 1
    assert complaints[0]['complaint_code'] == 'FN-TEST-001'

    # 2. Citizen is forbidden from staff assigned endpoint
    cit_res = client.get('/api/staff/complaints', headers={'Authorization': f'Bearer {cit_token}'})
    assert cit_res.status_code == 403

def test_citizen_cap_rejection(app, client):
    """Citizen registers; the 4th active citizen is rejected with 409 ('Citizen registration is full (3/3)')."""
    with app.app_context():
        execute_db("DELETE FROM users WHERE role = 'citizen'")

    # Register 3 citizens (MAX_CITIZENS = 3)
    for i in range(1, 4):
        res = client.post('/api/auth/register/citizen', json={
            'name': f'Citizen {i}',
            'email': f'citizen{i}@test.com',
            'phone': f'987654321{i}',
            'id_type': 'aadhaar',
            'id_number': f'12345678901{i}',
            'password': 'Password@123'
        })
        assert res.status_code == 201

    # 4th citizen registration must fail with 409
    res4 = client.post('/api/auth/register/citizen', json={
        'name': 'Citizen 4',
        'email': 'citizen4@test.com',
        'phone': '9876543219',
        'id_type': 'aadhaar',
        'id_number': '123456789019',
        'password': 'Password@123'
    })
    assert res4.status_code == 409
    data = res4.get_json()
    assert data['success'] is False
    assert "Citizen registration is full" in data['message']

def test_staff_registration_pending_and_approval_workflow(app, client):
    """
    Staff registers as pending (is_active=0) and cannot log in;
    after admin approval can log in;
    approval is blocked when 5 staff are already active.
    """
    with app.app_context():
        execute_db("DELETE FROM users")
        # Create 1 admin
        execute_db(
            "INSERT INTO users (id, name, email, password_hash, role, approval_status, is_active, created_at) VALUES (1, 'Admin', 'admin@test.gov.in', %s, 'admin', 'approved', 1, NOW())",
            (hash_password('Admin@123'),)
        )

    # 1. Staff registers
    res = client.post('/api/auth/register/staff', json={
        'name': 'Pending Worker',
        'email': 'pending.worker@test.com',
        'phone': '+91 98765 11111',
        'department': 'Roads & Streetlights',
        'password': 'Password@123'
    })
    assert res.status_code == 201
    assert "must approve your account before you can sign in" in res.get_json()['message'] or "Request submitted" in res.get_json()['message']

    # 2. Staff cannot log in while pending
    login_res = client.post('/api/auth/login', json={
        'email': 'pending.worker@test.com',
        'password': 'Password@123',
        'expected_role': 'staff'
    })
    assert login_res.status_code == 403
    assert "Your staff account is awaiting administrator approval." in login_res.get_json()['message']

    # Admin logs in
    admin_login = client.post('/api/auth/login', json={
        'email': 'admin@test.gov.in',
        'password': 'Admin@123',
        'expected_role': 'admin'
    })
    admin_token = admin_login.get_json()['data']['token']

    # Fetch pending staff list
    p_res = client.get('/api/admin/staff/pending', headers={'Authorization': f'Bearer {admin_token}'})
    assert p_res.status_code == 200
    pending_list = p_res.get_json()['data']['pending_staff']
    assert len(pending_list) >= 1
    staff_uid = [u['id'] for u in pending_list if u['email'] == 'pending.worker@test.com'][0]

    # 3. Admin approves staff
    appr_res = client.put(f'/api/admin/staff/{staff_uid}/approve', headers={'Authorization': f'Bearer {admin_token}'})
    assert appr_res.status_code == 200

    # 4. Now staff can log in successfully
    login_success = client.post('/api/auth/login', json={
        'email': 'pending.worker@test.com',
        'password': 'Password@123',
        'expected_role': 'staff'
    })
    assert login_success.status_code == 200
    assert login_success.get_json()['data']['user']['role'] == 'staff'

    # 5. Test approval blocked when 5 staff are already active
    with app.app_context():
        execute_db("DELETE FROM users WHERE role = 'staff'")
        for i in range(1, 6):
            execute_db(
                "INSERT INTO users (name, email, password_hash, role, approval_status, is_active, created_at) VALUES (%s, %s, %s, 'staff', 'approved', 1, NOW())",
                (f'Staff {i}', f'staff{i}@test.gov.in', hash_password('Staff@123'))
            )
        res_ins = execute_db(
            "INSERT INTO users (name, email, password_hash, role, approval_status, is_active, created_at) VALUES ('Over Limit', 'overlimit@test.gov.in', %s, 'staff', 'pending', 0, NOW())",
            (hash_password('Staff@123'),)
        )
        over_limit_id = res_ins['lastrowid']

    # Admin attempts to approve the 6th staff
    block_res = client.put(f'/api/admin/staff/{over_limit_id}/approve', headers={'Authorization': f'Bearer {admin_token}'})
    assert block_res.status_code == 409
    assert "Active staff limit reached" in block_res.get_json()['message']

def test_admin_registration_rules(app, client):
    """
    Admin registration fails with wrong or missing setup code,
    fails when an admin already exists,
    and succeeds on first-time setup.
    """
    with app.app_context():
        execute_db("DELETE FROM users") # Zero admins exist initially
    from app.routes.auth_routes import _admin_setup_attempts
    _admin_setup_attempts.clear()

    # Missing setup code fails
    res_missing = client.post('/api/auth/register/admin', json={
        'name': 'Admin Candidate',
        'email': 'candidate@test.gov.in',
        'password': 'Password@123'
    })
    assert res_missing.status_code == 400
    assert "Admin setup code is required." in res_missing.get_json()['message']

    # Wrong setup code fails
    res_wrong = client.post('/api/auth/register/admin', json={
        'name': 'Admin Candidate',
        'email': 'candidate@test.gov.in',
        'password': 'Password@123',
        'admin_setup_code': 'WRONG-SETUP-CODE-123'
    })
    assert res_wrong.status_code == 403
    assert "Invalid administrator setup code." in res_wrong.get_json()['message']

    # Succeeds on first-time setup with valid code
    res_success = client.post('/api/auth/register/admin', json={
        'name': 'Founding Admin',
        'email': 'founder@test.gov.in',
        'password': 'Password@123',
        'admin_setup_code': 'TEST-ADMIN-SETUP-CODE-2026'
    })
    assert res_success.status_code == 201
    assert res_success.get_json()['data']['user']['role'] == 'admin'

    # Second admin registration fails because an admin already exists (MAX_ADMINS = 1)
    res_duplicate_admin = client.post('/api/auth/register/admin', json={
        'name': 'Second Admin',
        'email': 'second.admin@test.gov.in',
        'password': 'Password@123',
        'admin_setup_code': 'TEST-ADMIN-SETUP-CODE-2026'
    })
    assert res_duplicate_admin.status_code == 409
    assert "An administrator already exists. Contact the current admin." in res_duplicate_admin.get_json()['message']

def test_client_sent_role_is_ignored_on_register(app, client):
    """A client-sent role=admin on citizen or staff endpoint is ignored; endpoint determines role."""
    with app.app_context():
        execute_db("DELETE FROM users WHERE email IN ('spoof1@test.com', 'spoof2@test.com')")

    # Spoof on citizen endpoint
    res1 = client.post('/api/auth/register/citizen', json={
        'name': 'Spoof Citizen',
        'email': 'spoof1@test.com',
        'phone': '9876543299',
        'id_type': 'voter_id',
        'id_number': 'XYZ9876543',
        'password': 'Password@123',
        'role': 'admin' # Should be ignored!
    })
    assert res1.status_code == 201
    assert res1.get_json()['data']['user']['role'] == 'citizen'

    # Spoof on staff endpoint
    res2 = client.post('/api/auth/register/staff', json={
        'name': 'Spoof Staff',
        'email': 'spoof2@test.com',
        'password': 'Password@123',
        'department': 'Water & Drainage',
        'role': 'admin' # Should be ignored!
    })
    assert res2.status_code == 201
    assert res2.get_json()['data']['user']['role'] == 'staff'

def test_login_pending_and_rejected_messages(app, client):
    """Login shows correct message for pending and rejected accounts."""
    with app.app_context():
        execute_db("DELETE FROM users WHERE email IN ('pending@test.com', 'rejected@test.com')")
        execute_db(
            "INSERT INTO users (name, email, password_hash, role, approval_status, is_active, created_at) VALUES ('Pending User', 'pending@test.com', %s, 'staff', 'pending', 0, NOW())",
            (hash_password('Password@123'),)
        )
        execute_db(
            "INSERT INTO users (name, email, password_hash, role, approval_status, is_active, created_at) VALUES ('Rejected User', 'rejected@test.com', %s, 'staff', 'rejected', 0, NOW())",
            (hash_password('Password@123'),)
        )

    # Pending login
    res_pen = client.post('/api/auth/login', json={
        'email': 'pending@test.com',
        'password': 'Password@123'
    })
    assert res_pen.status_code == 403
    assert "Your staff account is awaiting administrator approval." in res_pen.get_json()['message']

    # Rejected login
    res_rej = client.post('/api/auth/login', json={
        'email': 'rejected@test.com',
        'password': 'Password@123'
    })
    assert res_rej.status_code == 403
    assert "Your staff request was rejected." in res_rej.get_json()['message']


