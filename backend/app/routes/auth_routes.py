import re
import hmac
import time
from collections import defaultdict
from datetime import datetime, timezone
from flask import Blueprint, request, current_app
from flask_jwt_extended import (
    create_access_token, jwt_required, get_jwt_identity, get_jwt
)
from app.models.db import query_db, execute_db
from app.utils.security import hash_password, verify_password
from app.utils.helpers import api_response
from app.middleware.auth import get_current_user
from app.utils.validators import (
    validate_email_address,
    validate_password_rules,
    validate_account_payload,
    validate_citizen_phone,
    validate_citizen_identity,
    validation_error_response
)

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')

EMAIL_REGEX = r'^[\w\.-]+@[\w\.-]+\.\w+$'
PHONE_REGEX = r'^\+?[0-9\s-]{10,15}$'

# In-memory IP rate limiter for admin setup: max 5 attempts per 15 minutes (900 seconds)
_admin_setup_attempts = defaultdict(list)

def is_admin_setup_rate_limited(ip: str) -> bool:
    now = time.time()
    cutoff = now - 900
    _admin_setup_attempts[ip] = [t for t in _admin_setup_attempts[ip] if t > cutoff]
    if len(_admin_setup_attempts[ip]) >= 5:
        return True
    _admin_setup_attempts[ip].append(now)
    return False

def validate_password_strength(password: str):
    """Ensure password has min 8 characters with at least one letter and one number."""
    if not password or len(password) < 8:
        return 'Password must be at least 8 characters long.'
    if not re.search(r'[a-zA-Z]', password) or not re.search(r'[0-9]', password):
        return 'Password must contain at least one letter and one number.'
    return None

# ---------------------------------------------------------------------
# 1. Citizen Registration (POST /api/auth/register/citizen & /register)
# ---------------------------------------------------------------------

@auth_bp.route('/register/citizen', methods=['POST'])
@auth_bp.route('/register', methods=['POST'])
def register_citizen():
    """
    Public citizen registration.
    Enforces MAX_CITIZENS cap on active citizen accounts.
    Requires mandatory 10-digit mobile number and Aadhaar / Voter ID selection
    with format validation only (not official government verification).
    Full ID numbers are never stored in plain text, logged, or returned.
    Client-sent role field is strictly ignored; server assigns 'citizen'.
    """
    data = request.get_json() or {}
    is_valid, sanitized, err_resp = validate_account_payload(data, role='citizen', is_new_account=True)
    combined_fields = dict(err_resp['fields']) if (not is_valid and err_resp) else {}

    # Mandatory 10-digit phone number validation for citizen registration
    phone_res = validate_citizen_phone(data.get('phone'))
    if not phone_res['is_valid']:
        combined_fields['phone'] = phone_res['errors']
    else:
        combined_fields.pop('phone', None)

    # Mandatory Aadhaar / Voter ID format validation for citizen registration
    id_res = validate_citizen_identity(data.get('id_type'), data.get('id_number'))
    if not id_res['is_valid']:
        combined_fields.update(id_res['fields'])

    if combined_fields:
        combined_err = {
            "error": "validation_failed",
            "message": "Validation failed.",
            "fields": combined_fields
        }
        if err_resp and err_resp.get('suggestion'):
            combined_err['suggestion'] = err_resp['suggestion']
            combined_err['suggested_email'] = err_resp['suggested_email']
        return validation_error_response(combined_err)

    # Enforce MAX_CITIZENS cap on active citizen accounts
    max_citizens = current_app.config.get('MAX_CITIZENS', 20)
    active_cit_count = query_db(
        "SELECT COUNT(*) AS count FROM users WHERE role = 'citizen' AND is_active = 1",
        one=True
    )['count']
    if active_cit_count >= max_citizens:
        return api_response(False, f"Citizen registration is full ({active_cit_count}/{max_citizens}).", status_code=409)

    hashed = hash_password(sanitized['password'])
    # Protect identity number: store only salted bcrypt hash and last 4 masked chars (never plaintext)
    id_number_hash = hash_password(id_res['id_number'])
    id_last4 = id_res['id_number'][-4:]

    # Role is strictly hardcoded to 'citizen', approval_status to 'approved'
    result = execute_db(
        """
        INSERT INTO users (name, email, password_hash, phone, role, approval_status, department, id_type, id_number_hash, id_last4, is_active, created_at)
        VALUES (%s, %s, %s, %s, 'citizen', 'approved', NULL, %s, %s, %s, 1, NOW())
        """,
        (sanitized['name'], sanitized['email'], hashed, phone_res['normalized_phone'], id_res['id_type'], id_number_hash, id_last4)
    )

    user_id = result.get('lastrowid')
    user = query_db(
        "SELECT id, name, email, phone, role, approval_status, department, id_type, created_at FROM users WHERE id = %s",
        (user_id,),
        one=True
    )
    user['full_name'] = user['name']

    access_token = create_access_token(
        identity=str(user['id']),
        additional_claims={
            'role': 'citizen',
            'email': user['email'],
            'name': user['name'],
            'full_name': user['name']
        }
    )

    return api_response(
        True,
        'Citizen account registered successfully.',
        data={'user': user, 'token': access_token},
        status_code=201
    )

# ---------------------------------------------------------------------
# 2. Staff Registration (POST /api/auth/register/staff)
# ---------------------------------------------------------------------

@auth_bp.route('/register/staff', methods=['POST'])
def register_staff():
    """
    Staff technician account registration request.
    Created with approval_status='pending' and is_active=0.
    Requires administrator approval before sign in.
    Client-sent role field is strictly ignored; server assigns 'staff'.
    """
    data = request.get_json() or {}
    is_valid, sanitized, err_resp = validate_account_payload(data, role='staff', is_new_account=True)
    if not is_valid:
        return validation_error_response(err_resp)

    # Check pending + active staff spam cap (MAX_PENDING_STAFF)
    max_pending = current_app.config.get('MAX_PENDING_STAFF', 10)
    total_staff = query_db(
        "SELECT COUNT(*) AS count FROM users WHERE role = 'staff' AND approval_status IN ('pending', 'approved')",
        one=True
    )['count']
    if total_staff >= max_pending:
        return api_response(False, f"Staff registration cap reached ({total_staff}/{max_pending}). Please contact municipal administration.", status_code=409)

    department = (data.get('department') or data.get('category') or 'Roads & Streetlights').strip()
    hashed = hash_password(sanitized['password'])

    # Role is strictly 'staff', approval_status='pending', is_active=0
    result = execute_db(
        """
        INSERT INTO users (name, email, password_hash, phone, role, approval_status, department, is_active, created_at)
        VALUES (%s, %s, %s, %s, 'staff', 'pending', %s, 0, NOW())
        """,
        (sanitized['name'], sanitized['email'], hashed, sanitized['phone'], department)
    )

    user_id = result.get('lastrowid')
    user = query_db("SELECT id, name, email, phone, role, approval_status, department, created_at FROM users WHERE id = %s", (user_id,), one=True)
    user['full_name'] = user['name']

    return api_response(
        True,
        'Request sent. The administrator must approve your account before you can sign in.',
        data={'user': user},
        status_code=201
    )

# ---------------------------------------------------------------------
# 3. Admin Registration (POST /api/auth/register/admin)
# ---------------------------------------------------------------------

@auth_bp.route('/register/admin', methods=['POST'])
def register_admin():
    """
    Administrative account registration.
    Restricted: Rate limited (5 per 15 min per IP).
    Requires valid ADMIN_SETUP_CODE compared via hmac.compare_digest.
    Enforces MAX_ADMINS cap (default 1). Never reveals whether email exists on invalid code.
    Client-sent role field is strictly ignored; server assigns 'admin'.
    """
    ip = request.remote_addr or '127.0.0.1'
    if is_admin_setup_rate_limited(ip):
        return api_response(False, "Too many administrative setup attempts. Please try again later.", status_code=429)

    data = request.get_json() or {}
    setup_code = (data.get('admin_setup_code') or data.get('setup_code') or '').strip()
    configured_code = (current_app.config.get('ADMIN_SETUP_CODE') or '').strip()

    # Enforce MAX_ADMINS limit
    max_admins = current_app.config.get('MAX_ADMINS', 2)
    admin_count = query_db(
        "SELECT COUNT(*) AS count FROM users WHERE role = 'admin' AND is_active = 1",
        one=True
    )['count']
    if admin_count >= max_admins:
        return api_response(False, "An administrator already exists. Contact the current admin.", status_code=409)

    # Enforce Admin Setup Code
    if not setup_code:
        return api_response(False, "Admin setup code is required.", status_code=400)
    if not configured_code or not hmac.compare_digest(setup_code, configured_code):
        return api_response(False, "Invalid administrator setup code.", status_code=403)

    is_valid, sanitized, err_resp = validate_account_payload(data, role='admin', is_new_account=True)
    if not is_valid:
        return validation_error_response(err_resp)

    hashed = hash_password(sanitized['password'])

    # Role is strictly 'admin', approval_status='approved', is_active=1
    result = execute_db(
        """
        INSERT INTO users (name, email, password_hash, phone, role, approval_status, department, is_active, created_at)
        VALUES (%s, %s, %s, %s, 'admin', 'approved', 'Administration', 1, NOW())
        """,
        (sanitized['name'], sanitized['email'], hashed, sanitized['phone'])
    )

    user_id = result.get('lastrowid')
    user = query_db("SELECT id, name, email, phone, role, approval_status, department, created_at FROM users WHERE id = %s", (user_id,), one=True)
    user['full_name'] = user['name']

    access_token = create_access_token(
        identity=str(user['id']),
        additional_claims={
            'role': 'admin',
            'email': user['email'],
            'name': user['name'],
            'full_name': user['name']
        }
    )

    return api_response(
        True,
        'Administrator account created successfully.',
        data={'user': user, 'token': access_token},
        status_code=201
    )

# ---------------------------------------------------------------------
# Live Email Validation (POST /api/auth/validate-email)
# ---------------------------------------------------------------------

@auth_bp.route('/validate-email', methods=['POST'])
def check_email_validity():
    """
    Public live email validation endpoint for onBlur checking and typo detection.
    Returns normalized email, validation errors, and typo suggestions.
    """
    data = request.get_json() or {}
    email_input = data.get('email', '')
    role = data.get('role', 'citizen')
    check_unique = data.get('check_unique', True)

    result = validate_email_address(email_input, role=role, check_unique=check_unique)
    return api_response(True, 'Email validated.', data=result)

# ---------------------------------------------------------------------
# 4. Authentication Login (POST /api/auth/login)
# ---------------------------------------------------------------------

@auth_bp.route('/login', methods=['POST'])
def login():
    """
    Authenticate user with email and password, returning JWT access token.
    Enforces:
    - Case-insensitive email lookup
    - Bcrypt verification
    - Pending approval notice (403): 'Your staff account is awaiting administrator approval.'
    - Rejected request notice (403): 'Your staff request was rejected.'
    - Deactivated account notice (403): 'Account is deactivated. Please contact municipal administration.'
    - Expected role validation (403)
    """
    data = request.get_json() or {}
    email = (data.get('email') or '').strip().lower()
    password = data.get('password', '')
    expected_role = (data.get('expected_role') or data.get('role') or '').strip().lower()

    if not email or not password:
        return api_response(False, 'Email and password are required.', status_code=400)

    user = query_db(
        "SELECT id, name, email, password_hash, phone, role, approval_status, department, is_active FROM users WHERE LOWER(TRIM(email)) = %s",
        (email,),
        one=True
    )

    if not user or not verify_password(user['password_hash'], password):
        return api_response(False, 'Invalid email or password.', status_code=401)

    # Check approval status
    approval_status = (user.get('approval_status') or 'approved').strip().lower()
    if approval_status == 'pending':
        return api_response(False, 'Your staff account is awaiting administrator approval.', status_code=403)
    if approval_status == 'rejected':
        return api_response(False, 'Your staff request was rejected.', status_code=403)

    # Check active status
    if not user.get('is_active', 1):
        return api_response(False, 'Account is deactivated. Please contact municipal administration.', status_code=403)

    actual_role = (user.get('role') or '').strip().lower()
    if expected_role and actual_role != expected_role:
        return api_response(
            False,
            f"Access forbidden: You cannot sign in as '{expected_role.capitalize()}'. Your account is registered as '{actual_role.capitalize()}'.",
            status_code=403
        )

    access_token = create_access_token(
        identity=str(user['id']),
        additional_claims={
            'role': actual_role,
            'email': user['email'],
            'name': user['name'],
            'full_name': user['name']
        }
    )

    safe_user = {
        'id': user['id'],
        'name': user['name'],
        'full_name': user['name'],
        'email': user['email'],
        'phone': user['phone'],
        'role': actual_role,
        'approval_status': approval_status,
        'department': user.get('department')
    }

    return api_response(
        True,
        f'Welcome back, {user["name"]}!',
        data={'user': safe_user, 'token': access_token}
    )

@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """
    Revoke current JWT by adding its unique jti to the revoked_tokens blocklist.
    Prevents token reuse even before natural expiration.
    """
    jwt_data = get_jwt()
    jti = jwt_data.get('jti')
    exp_timestamp = jwt_data.get('exp')
    expires_at = datetime.fromtimestamp(exp_timestamp, tz=timezone.utc).strftime('%Y-%m-%d %H:%M:%S') if exp_timestamp else datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')

    execute_db(
        "INSERT INTO revoked_tokens (jti, revoked_at, expires_at) VALUES (%s, NOW(), %s)",
        (jti, expires_at)
    )

    return api_response(True, 'Successfully logged out and session revoked.')

@auth_bp.route('/me', methods=['GET'])
@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def profile():
    """Get authenticated user profile."""
    user = get_current_user()
    if not user:
        return api_response(False, 'User not found.', status_code=404)
    return api_response(True, 'Profile loaded.', data={'user': user})

@auth_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    """Update profile details (name, phone, optional password change)."""
    user = get_current_user()
    if not user:
        return api_response(False, 'User not found.', status_code=404)

    data = request.get_json() or {}
    name = (data.get('name') or data.get('full_name') or '').strip()
    phone = data.get('phone', '').strip()
    current_password = data.get('current_password')
    new_password = data.get('new_password')

    updates = []
    params = []

    if name:
        updates.append("name = %s")
        params.append(name)

    if phone is not None:
        updates.append("phone = %s")
        params.append(phone)

    if new_password:
        if not current_password:
            return api_response(False, 'Current password is required to set a new password.', status_code=400)
        stored = query_db("SELECT password_hash FROM users WHERE id = %s", (user['id'],), one=True)
        if not verify_password(stored['password_hash'], current_password):
            return api_response(False, 'Incorrect current password.', status_code=400)
        pwd_res = validate_password_rules(new_password, name=name or user['name'], email=user['email'])
        if not pwd_res['is_valid']:
            return validation_error_response({"password": pwd_res['errors']})
        updates.append("password_hash = %s")
        params.append(hash_password(new_password))

    if updates:
        params.append(user['id'])
        execute_db(f"UPDATE users SET {', '.join(updates)} WHERE id = %s", tuple(params))

    updated_user = query_db(
        "SELECT id, name, email, phone, role, created_at FROM users WHERE id = %s",
        (user['id'],),
        one=True
    )
    updated_user['full_name'] = updated_user['name']
    return api_response(True, 'Profile updated successfully.', data={'user': updated_user})
