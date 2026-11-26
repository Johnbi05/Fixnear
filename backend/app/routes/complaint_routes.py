import math
import re
import time
from datetime import datetime
from flask import Blueprint, request
from flask_jwt_extended import jwt_required
from app.models.db import query_db, execute_db
from app.middleware.auth import role_required, get_current_user
from app.utils.security import save_uploaded_file
from app.utils.helpers import api_response, generate_complaint_code, normalize_complaint_code
from app.utils.validators import validate_contact_phone, validation_error_response
from app.services.duplicate_detector import find_duplicate_candidates
from app.services.notification_service import notify_status_change

complaint_bp = Blueprint('complaints', __name__, url_prefix='/api/complaints')

# ---------------------------------------------------------------------
# In-memory IP Rate Limiter for Public Complaint Tracking
# Policy: Max 30 requests per minute per IP address
# ---------------------------------------------------------------------
_public_track_rate_limits = {}

def check_public_track_rate_limit(ip: str, limit: int = 30, window: int = 60) -> bool:
    """Return True if rate limit is exceeded, False otherwise."""
    now = time.time()
    timestamps = _public_track_rate_limits.get(ip, [])
    valid_timestamps = [t for t in timestamps if now - t < window]
    if len(valid_timestamps) >= limit:
        _public_track_rate_limits[ip] = valid_timestamps
        return True
    valid_timestamps.append(now)
    _public_track_rate_limits[ip] = valid_timestamps
    return False

# ---------------------------------------------------------------------
# Public Endpoints
# ---------------------------------------------------------------------

@complaint_bp.route('/track/<path:code>', methods=['GET'])
@complaint_bp.route('/public/track/<path:code>', methods=['GET'])
def public_track_complaint(code):
    """
    Public, unauthenticated complaint tracking endpoint.
    - Needs NO JWT token.
    - Tolerant code input: trims spaces, case-insensitive, normalizes FN-2026-5, FN-2026-0005, FN-2026-00005.
    - Rate limited to 30 requests/min per IP (returns 429).
    - Privacy-safe: returns only public fields (code, title, description, category, location, status, dates, public timeline).
    - NEVER leaks citizen names, emails, phones, staff names, contact details, internal notes, or duplicate links.
    - Returns 404 with clear message: 'No complaint found for this code. Check the code and try again.'
    """
    client_ip = request.headers.get('X-Forwarded-For', request.remote_addr or '127.0.0.1').split(',')[0].strip()
    if check_public_track_rate_limit(client_ip):
        return api_response(False, 'Rate limit exceeded. Please wait a minute before searching again.', status_code=429)

    norm_code = normalize_complaint_code(code)
    if not norm_code:
        return api_response(False, 'Please type your complaint code', status_code=400)

    # Tolerant code lookup: accepts FN-2026-5, FN-2026-0005, FN-2026-00005, 5
    clean_raw = str(code).strip().upper()
    norm_5 = norm_code
    norm_4 = ""
    m = re.match(r'^(?:FN-)?(\d{4})-(\d+)$', clean_raw)
    if m:
        norm_4 = f"FN-{m.group(1)}-{int(m.group(2)):04d}"

    # Lookup by normalized code, variations, or numeric ID
    if str(code).strip().isdigit():
        id_clause = "(c.complaint_code = %s OR c.complaint_code = %s OR c.complaint_code = %s OR c.id = %s)"
        params = (norm_5, norm_4 or norm_5, clean_raw, int(str(code).strip()))
    else:
        id_clause = "(c.complaint_code = %s OR c.complaint_code = %s OR c.complaint_code = %s)"
        params = (norm_5, norm_4 or norm_5, clean_raw)

    complaint = query_db(
        f"""
        SELECT c.id, c.complaint_code, c.title, c.description, c.location_text,
               c.location_text AS address, c.priority, c.status,
               c.created_at, c.updated_at, c.resolution_notes AS resolution_remarks,
               cat.name AS category_name
        FROM complaints c
        JOIN categories cat ON c.category_id = cat.id
        WHERE {id_clause}
        """,
        params,
        one=True
    )

    if not complaint:
        return api_response(False, 'We could not find this code. Check it and try again.', status_code=404)

    # Fetch status history with ONLY public remarks
    raw_history = query_db(
        """
        SELECT h.new_status AS status, h.remarks, h.changed_at
        FROM complaint_status_history h
        WHERE h.complaint_id = %s
        ORDER BY h.changed_at ASC
        """,
        (complaint['id'],)
    )

    timeline = []
    for h in raw_history:
        rem = h.get('remarks') or ''
        # Filter out internal call notes or admin internal remarks from public tracker
        if rem.startswith('[Call Note]') or rem.startswith('[Internal]'):
            continue
        timeline.append({
            'status': h['status'],
            'to_status': h['status'],
            'date': h['changed_at'],
            'created_at': h['changed_at'],
            'remark': rem or f"Status updated to {h['status']}.",
            'remarks': rem or f"Status updated to {h['status']}."
        })

    if not timeline and complaint.get('created_at'):
        timeline.append({
            'status': 'Reported',
            'to_status': 'Reported',
            'date': complaint['created_at'],
            'created_at': complaint['created_at'],
            'remark': 'Complaint registered in municipal tracking system.',
            'remarks': 'Complaint registered in municipal tracking system.'
        })

    public_data = {
        'complaint_code': complaint['complaint_code'],
        'title': complaint['title'],
        'description': complaint['description'],
        'category': complaint.get('category_name', 'General Maintenance'),
        'category_name': complaint.get('category_name', 'General Maintenance'),
        'location': complaint.get('location_text', ''),
        'location_text': complaint.get('location_text', ''),
        'address': complaint.get('location_text', ''),
        'priority': complaint.get('priority', 'medium'),
        'status': complaint['status'],
        'created_at': complaint['created_at'],
        'created_date': complaint['created_at'],
        'updated_at': complaint.get('updated_at'),
        'resolution_remarks': complaint.get('resolution_remarks') or '',
        'timeline': timeline
    }

    return api_response(True, 'Complaint tracking details loaded.', data={
        'complaint': public_data,
        'history': timeline,
        'timeline': timeline,
        **public_data
    })

# ---------------------------------------------------------------------
# Forgot Complaint Code Lookup (POST /api/complaints/public/forgot-code)
# ---------------------------------------------------------------------

_public_forgot_rate_limits = {}

def check_public_forgot_rate_limit(ip: str, limit: int = 15, window: int = 60) -> bool:
    now = time.time()
    timestamps = _public_forgot_rate_limits.get(ip, [])
    valid_timestamps = [t for t in timestamps if now - t < window]
    if len(valid_timestamps) >= limit:
        _public_forgot_rate_limits[ip] = valid_timestamps
        return True
    valid_timestamps.append(now)
    _public_forgot_rate_limits[ip] = valid_timestamps
    return False

@complaint_bp.route('/public/forgot-code', methods=['POST'])
@complaint_bp.route('/public/complaints/forgot-code', methods=['POST'])
@complaint_bp.route('/forgot-code', methods=['POST'])
def forgot_complaint_code():
    """
    Recover complaint codes using the phone number entered during registration or complaint submission.
    Returns complaint codes and public status details strictly without PII (no names, phones, or emails).
    Rate limited to 15 requests per minute per IP address.
    """
    client_ip = request.headers.get('X-Forwarded-For', request.remote_addr or '127.0.0.1').split(',')[0].strip()
    if check_public_forgot_rate_limit(client_ip):
        return api_response(False, 'Rate limit exceeded. Please wait a minute before searching again.', status_code=429)

    data = request.get_json() or {}
    phone_input = str(data.get('phone') or '').strip()
    clean_digits = re.sub(r'\D', '', phone_input)

    if not clean_digits or len(clean_digits) < 10:
        return api_response(False, 'Please provide a valid 10-digit phone number.', status_code=400)

    # Use the last 10 digits for standard phone matching
    match_digits = clean_digits[-10:]

    rows = query_db(
        """
        SELECT c.complaint_code, c.title, c.status, c.created_at, cat.name AS category_name
        FROM complaints c
        JOIN users u ON c.user_id = u.id
        JOIN categories cat ON c.category_id = cat.id
        WHERE REPLACE(REPLACE(REPLACE(u.phone, ' ', ''), '-', ''), '+', '') LIKE %s
        ORDER BY c.created_at DESC
        """,
        (f"%{match_digits}%",)
    )

    complaints_list = []
    codes_list = []
    for r in rows:
        codes_list.append(r['complaint_code'])
        complaints_list.append({
            'complaint_code': r['complaint_code'],
            'title': r['title'],
            'category': r['category_name'],
            'status': r['status'],
            'created_at': r['created_at']
        })

    if not codes_list:
        return api_response(True, 'No complaints found for this phone number.', data={'codes': [], 'complaints': []})

    return api_response(
        True,
        f"Found {len(codes_list)} complaint{'s' if len(codes_list) > 1 else ''} for this phone number.",
        data={
            'codes': codes_list,
            'complaints': complaints_list
        }
    )


@complaint_bp.route('/categories', methods=['GET'])
def get_categories():
    """Fetch active civic problem categories."""
    categories = query_db(
        "SELECT id, name, description FROM categories ORDER BY name ASC"
    )
    for cat in categories:
        cat['default_priority'] = 'medium'
    return api_response(True, 'Categories retrieved.', data=categories)

@complaint_bp.route('/public/stats', methods=['GET'])
def public_stats():
    """Public summary statistics for landing page hero and metrics counters."""
    total = query_db("SELECT COUNT(*) AS count FROM complaints", one=True)['count']
    resolved = query_db("SELECT COUNT(*) AS count FROM complaints WHERE status IN ('Resolved', 'Closed')", one=True)['count']
    in_progress = query_db("SELECT COUNT(*) AS count FROM complaints WHERE status = 'In Progress'", one=True)['count']
    citizens = query_db("SELECT COUNT(*) AS count FROM users WHERE role = 'citizen'", one=True)['count']

    resolution_rate = round((resolved / total * 100), 1) if total > 0 else 100.0

    return api_response(True, 'Public stats retrieved.', data={
        'total_complaints': total,
        'resolved_complaints': resolved,
        'in_progress_complaints': in_progress,
        'total_citizens': citizens,
        'resolution_rate': resolution_rate
    })

@complaint_bp.route('/public/recent', methods=['GET'])
def public_recent_resolved():
    """Public feed of recent successfully resolved civic issues."""
    recent = query_db("""
        SELECT c.complaint_code, c.title, c.location_text, c.location_text AS address,
               c.status, c.resolution_notes, c.resolution_notes AS resolution_remarks,
               c.updated_at, c.updated_at AS resolved_at, cat.name AS category_name
        FROM complaints c
        JOIN categories cat ON c.category_id = cat.id
        WHERE c.status IN ('Resolved', 'Closed')
        ORDER BY c.updated_at DESC
        LIMIT 6
    """)
    return api_response(True, 'Recent resolved complaints.', data=recent)

# ---------------------------------------------------------------------
# Duplicate Detection Pre-check
# ---------------------------------------------------------------------

@complaint_bp.route('/check-duplicate', methods=['POST'])
@jwt_required(optional=True)
def check_duplicate():
    """
    Check for potential duplicate complaints before submission.
    Provides non-sensitive candidate preview to user.
    """
    data = request.get_json() or {}
    category_id = data.get('category_id')
    title = data.get('title', '').strip()
    description = data.get('description', '').strip()
    address = (data.get('location_text') or data.get('address') or '').strip()
    latitude = data.get('latitude')
    longitude = data.get('longitude')

    if not category_id or not title:
        return api_response(False, 'category_id and title are required for similarity evaluation.', status_code=400)

    try:
        category_id = int(category_id)
    except ValueError:
        return api_response(False, 'Invalid category_id format.', status_code=400)

    candidates = find_duplicate_candidates(
        category_id=category_id,
        title=title,
        description=description,
        address=address,
        latitude=latitude,
        longitude=longitude
    )

    return api_response(True, 'Duplicate check completed.', data={
        'has_potential_duplicates': len(candidates) > 0,
        'count': len(candidates),
        'candidates': candidates
    })

# ---------------------------------------------------------------------
# Citizen & Guest Complaint Submission
# ---------------------------------------------------------------------

@complaint_bp.route('', methods=['POST'])
@jwt_required(optional=True)
def create_complaint():
    """
    Submit a new local complaint (citizens and guests).
    Handles multipart/form-data or application/json with optional photo attachment.
    - Citizens: contact_phone prefilled/optional, call_consent optional.
    - Guests: contact_phone is strictly required, validated according to Indian mobile standards.
    """
    user = get_current_user()

    if user and user.get('role') not in ('citizen',):
        return api_response(False, 'Only citizens and guests can submit complaints.', status_code=403)

    is_guest = (user is None)

    if request.is_json:
        data = request.get_json() or {}
        title = (data.get('title') or '').strip()
        category_id = data.get('category_id')
        description = (data.get('description') or '').strip()
        location_text = (data.get('location_text') or data.get('address') or '').strip()
        latitude = data.get('latitude')
        longitude = data.get('longitude')
        duplicate_of = data.get('duplicate_of') or data.get('duplicate_of_id')
        priority = data.get('priority', 'medium').lower()
        contact_phone = (data.get('contact_phone') or data.get('phone') or '').strip()
        call_consent_raw = data.get('call_consent')
        landmark = (data.get('landmark') or '').strip()
    else:
        title = (request.form.get('title') or '').strip()
        category_id = request.form.get('category_id')
        description = (request.form.get('description') or '').strip()
        location_text = (request.form.get('location_text') or request.form.get('address') or '').strip()
        latitude = request.form.get('latitude')
        longitude = request.form.get('longitude')
        duplicate_of = request.form.get('duplicate_of') or request.form.get('duplicate_of_id')
        priority = (request.form.get('priority') or 'medium').lower()
        contact_phone = (request.form.get('contact_phone') or request.form.get('phone') or '').strip()
        call_consent_raw = request.form.get('call_consent')
        landmark = (request.form.get('landmark') or '').strip()

    errors = {}
    if not title or len(title) < 5:
        errors['title'] = 'Title must be at least 5 characters.'
    if not category_id:
        errors['category_id'] = 'Please select a valid category.'
    if not description or len(description) < 10:
        errors['description'] = 'Please provide a detailed description (at least 10 characters).'
    if not location_text or len(location_text) < 5:
        errors['location_text'] = 'Detailed address / location is required.'

    if errors:
        return api_response(False, 'Validation failed.', errors=errors, status_code=400)

    # Validate category exists
    cat = query_db("SELECT id, name FROM categories WHERE id = %s", (category_id,), one=True)
    if not cat:
        return api_response(False, 'Selected category does not exist.', status_code=400)

    # Phone validation (required for guest, optional for citizen)
    if not contact_phone and user and user.get('phone'):
        contact_phone = user.get('phone', '')

    phone_res = validate_contact_phone(contact_phone, is_required=is_guest)
    if not phone_res['is_valid']:
        return validation_error_response({
            'contact_phone': phone_res['errors']
        }, message="Validation failed.", status_code=400)

    normalized_phone = phone_res['normalized_phone']
    call_consent = 1 if call_consent_raw in (True, 1, '1', 'true', 'True', 'on') else 0

    # Determine user_id to associate with complaint
    if is_guest:
        guest_row = query_db("SELECT id FROM users WHERE email = 'guest@fixnear.local'", one=True)
        if guest_row:
            submitting_user_id = guest_row['id']
        else:
            res = execute_db(
                "INSERT INTO users (name, email, password_hash, role, approval_status, is_active) VALUES ('Guest Citizen', 'guest@fixnear.local', '!', 'citizen', 'approved', 1)"
            )
            submitting_user_id = res['lastrowid']
        reporter_name = 'Guest Citizen'
    else:
        submitting_user_id = user['id']
        reporter_name = user['name']

    # Process image upload if provided
    image_path = None
    if 'image' in request.files:
        uploaded_file = request.files['image']
        if uploaded_file and uploaded_file.filename != '':
            try:
                image_path = save_uploaded_file(uploaded_file, subfolder='complaints')
            except ValueError as e:
                return api_response(False, str(e), status_code=400)

    complaint_code = generate_complaint_code()
    if priority not in ('low', 'medium', 'high', 'urgent'):
        priority = 'medium'

    lat_val = float(latitude) if latitude and latitude != '' else None
    lng_val = float(longitude) if longitude and longitude != '' else None
    dup_id_val = int(duplicate_of) if duplicate_of and duplicate_of != '' else None

    # Insert complaint record
    result = execute_db(
        """
        INSERT INTO complaints (
            complaint_code, user_id, category_id, title, description, location_text,
            contact_phone, call_consent, landmark,
            latitude, longitude, image_path, priority, status, duplicate_of,
            created_at, updated_at
        ) VALUES (
            %s, %s, %s, %s, %s, %s,
            %s, %s, %s,
            %s, %s, %s, %s, 'Reported', %s,
            NOW(), NOW()
        )
        """,
        (
            complaint_code, submitting_user_id, cat['id'], title, description, location_text,
            normalized_phone, call_consent, landmark or None,
            lat_val, lng_val, image_path, priority, dup_id_val
        )
    )

    complaint_id = result.get('lastrowid')

    # Audit History Log for creation
    history_remarks = 'Complaint logged by citizen' if not is_guest else 'Complaint logged by guest reporter'
    execute_db(
        """
        INSERT INTO complaint_status_history (complaint_id, old_status, new_status, changed_by, remarks, changed_at)
        VALUES (%s, NULL, 'Reported', %s, %s, NOW())
        """,
        (complaint_id, submitting_user_id, history_remarks)
    )

    # Fetch created complaint with aliases
    created = query_db(
        """
        SELECT c.*, c.user_id AS citizen_id, c.location_text AS address,
               cat.name AS category_name, u.name AS citizen_name, u.name AS full_name
        FROM complaints c
        JOIN categories cat ON c.category_id = cat.id
        JOIN users u ON c.user_id = u.id
        WHERE c.id = %s
        """,
        (complaint_id,),
        one=True
    )

    # Notify Citizen and Admin
    if not is_guest:
        notify_status_change(created, 'Reported', changed_by_name=reporter_name)

    return api_response(
        True,
        f"Complaint registered successfully with reference {complaint_code}.",
        data=created,
        status_code=201
    )

# ---------------------------------------------------------------------
# Citizen Own Complaints (GET /api/complaints/my)
# ---------------------------------------------------------------------

@complaint_bp.route('/my', methods=['GET'])
@role_required('citizen')
def get_my_complaints():
    """Retrieve logged-in citizen's complaints."""
    user = get_current_user()
    rows = query_db("""
        SELECT c.*, c.user_id AS citizen_id, c.location_text AS address,
               cat.name AS category_name,
               staff.name AS assigned_staff_name
        FROM complaints c
        JOIN categories cat ON c.category_id = cat.id
        LEFT JOIN users staff ON c.assigned_staff_id = staff.id
        WHERE c.user_id = %s
        ORDER BY c.created_at DESC
    """, (user['id'],))
    return api_response(True, 'My complaints retrieved.', data={'complaints': rows, 'total': len(rows)})

# ---------------------------------------------------------------------
# List Complaints (Role-Aware Isolation)
# ---------------------------------------------------------------------

@complaint_bp.route('', methods=['GET'])
@jwt_required()
def list_complaints():
    """
    List complaints according to the caller's role:
    - Citizen: Strictly only their own complaints.
    - Staff: Strictly only complaints assigned to them.
    - Admin: All complaints in the municipality.
    Supports search query, status filter, category filter, priority filter, and pagination.
    """
    user = get_current_user()
    if not user:
        return api_response(False, 'User account not found.', status_code=401)

    role = user['role']
    q = request.args.get('q', '').strip()
    status = request.args.get('status', '').strip()
    category_id = request.args.get('category_id', '').strip()
    priority = request.args.get('priority', '').strip()
    page = max(1, int(request.args.get('page', 1)))
    limit = min(100, max(1, int(request.args.get('limit', 15))))
    offset = (page - 1) * limit

    where_clauses = []
    params = []

    # Strict Role Isolation
    if role == 'citizen':
        where_clauses.append("c.user_id = %s")
        params.append(user['id'])
    elif role == 'staff':
        where_clauses.append("c.assigned_staff_id = %s")
        params.append(user['id'])
    # Admin sees all

    # Optional Filters
    if q:
        where_clauses.append("(c.complaint_code LIKE %s OR c.title LIKE %s OR c.location_text LIKE %s)")
        search_term = f"%{q}%"
        params.extend([search_term, search_term, search_term])

    if status and status.lower() != 'all':
        where_clauses.append("c.status = %s")
        params.append(status)

    if category_id and category_id.lower() != 'all':
        where_clauses.append("c.category_id = %s")
        params.append(category_id)

    if priority and priority.lower() != 'all':
        where_clauses.append("c.priority = %s")
        params.append(priority)

    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

    # Count total matching rows
    count_sql = f"SELECT COUNT(*) AS total FROM complaints c {where_sql}"
    total_row = query_db(count_sql, tuple(params), one=True)
    total_count = total_row['total'] if total_row else 0

    # Query paginated rows
    query_sql = f"""
        SELECT c.*, c.user_id AS citizen_id, c.location_text AS address,
               c.resolution_notes AS resolution_remarks,
               cat.name AS category_name,
               citizen.name AS citizen_name, citizen.name AS full_name,
               staff.name AS assigned_staff_name
        FROM complaints c
        JOIN categories cat ON c.category_id = cat.id
        JOIN users citizen ON c.user_id = citizen.id
        LEFT JOIN users staff ON c.assigned_staff_id = staff.id
        {where_sql}
        ORDER BY c.created_at DESC
        LIMIT %s OFFSET %s
    """
    query_params = list(params) + [limit, offset]
    rows = query_db(query_sql, tuple(query_params))

    # Redact sensitive contact phone information based on caller role
    for row in rows:
        r_phone = row.get('contact_phone')
        r_consent = bool(row.get('call_consent'))
        if role == 'staff':
            if not r_consent or not r_phone:
                row['contact_phone'] = None
                row['call_consent'] = False
            elif row.get('status') == 'Closed':
                digits = re.sub(r'\D', '', r_phone)
                if len(digits) >= 10:
                    row['contact_phone'] = f"+91 {digits[-10:-5]} *****"
                else:
                    row['contact_phone'] = None
        elif role == 'citizen':
            if row.get('user_id') != user['id']:
                row['contact_phone'] = None
                row['call_consent'] = False

    return api_response(True, 'Complaints retrieved.', data={
        'complaints': rows,
        'pagination': {
            'total': total_count,
            'page': page,
            'limit': limit,
            'total_pages': math.ceil(total_count / limit) if limit > 0 else 1
        }
    })

# ---------------------------------------------------------------------
# Complaint Details & Audit History
# ---------------------------------------------------------------------

@complaint_bp.route('/<identifier>', methods=['GET'])
@jwt_required(optional=True)
def get_complaint_detail(identifier):
    """
    Retrieve full complaint details and complete lifecycle history.
    - If unauthenticated guest: allows public tracking of status and history (contact info redacted).
    - If authenticated citizen: can view full details of their own complaints.
    - If authenticated staff: can view assigned complaints. Phone visible only if call_consent=True, masked if Closed.
    - If authenticated admin: can view any complaint and see full contact phone.
    """
    user = get_current_user()

    # Identifier can be numeric ID or complaint_code like FN-2026-00001 (normalized)
    norm_id = normalize_complaint_code(identifier)
    if str(identifier).strip().isdigit():
        id_clause = "(c.id = %s OR c.complaint_code = %s)"
        params = (int(str(identifier).strip()), norm_id)
    else:
        id_clause = "c.complaint_code = %s"
        params = (norm_id,)

    complaint = query_db(
        f"""
        SELECT c.*, c.user_id AS citizen_id, c.location_text AS address,
               c.resolution_notes AS resolution_remarks, c.duplicate_of AS duplicate_of_id,
               cat.name AS category_name,
               citizen.name AS citizen_name, citizen.name AS full_name,
               citizen.email AS citizen_email, citizen.phone AS citizen_phone,
               staff.name AS assigned_staff_name,
               dup.complaint_code AS duplicate_of_code
        FROM complaints c
        JOIN categories cat ON c.category_id = cat.id
        JOIN users citizen ON c.user_id = citizen.id
        LEFT JOIN users staff ON c.assigned_staff_id = staff.id
        LEFT JOIN complaints dup ON c.duplicate_of = dup.id
        WHERE {id_clause}
        """,
        params,
        one=True
    )

    if not complaint:
        return api_response(False, 'Complaint not found.', status_code=404)

    # Fetch complete status history audit log
    history = query_db(
        """
        SELECT h.id, h.complaint_id, h.old_status, h.new_status, h.remarks, h.changed_at,
               h.old_status AS from_status, h.new_status AS to_status, h.changed_at AS created_at,
               u.name AS changed_by_name, u.role AS changed_by_role
        FROM complaint_status_history h
        JOIN users u ON h.changed_by = u.id
        WHERE h.complaint_id = %s
        ORDER BY h.changed_at ASC
        """,
        (complaint['id'],)
    )

    # Public Unauthenticated Tracking
    if not user:
        public_data = dict(complaint)
        for sensitive_field in ['citizen_email', 'citizen_phone', 'citizen_name', 'full_name',
                                'assigned_staff_name', 'staff_department', 'duplicate_of_id',
                                'duplicate_of_code', 'user_id', 'citizen_id', 'assigned_staff_id',
                                'contact_phone', 'call_consent']:
            public_data.pop(sensitive_field, None)
        pub_history = [
            h for h in history
            if not ((h.get('remarks') or '').startswith('[Call Note]') or (h.get('remarks') or '').startswith('[Internal]'))
        ]
        return api_response(True, 'Complaint details loaded.', data={
            'complaint': public_data,
            'history': pub_history,
            **public_data
        })

    # Enforce Role-Based Ownership Isolation
    role = user['role']
    if role == 'citizen' and complaint['user_id'] != user['id']:
        return api_response(False, 'Access denied. You can only view complaints submitted by your account.', status_code=403)
    if role == 'staff' and complaint.get('assigned_staff_id') != user['id']:
        return api_response(False, 'Access denied. You can only view complaints specifically assigned to you.', status_code=403)

    raw_phone = complaint.get('contact_phone')
    call_consent = bool(complaint.get('call_consent'))

    if role == 'admin':
        complaint['contact_phone'] = raw_phone
        complaint['call_consent'] = call_consent
    elif role == 'staff':
        if not call_consent or not raw_phone:
            complaint['contact_phone'] = None
            complaint['call_consent'] = False
        else:
            complaint['call_consent'] = True
            if complaint.get('status') == 'Closed':
                digits = re.sub(r'\D', '', raw_phone)
                if len(digits) >= 10:
                    ten = digits[-10:]
                    complaint['contact_phone'] = f"+91 {ten[:5]} *****"
                else:
                    complaint['contact_phone'] = "+91 ***** *****"
            else:
                complaint['contact_phone'] = raw_phone
    elif role == 'citizen':
        complaint['contact_phone'] = raw_phone
        complaint['call_consent'] = call_consent

    return api_response(True, 'Complaint details loaded.', data={
        'complaint': complaint,
        'history': history,
        **complaint
    })

# ---------------------------------------------------------------------
# Staff & Admin Call Note
# ---------------------------------------------------------------------

@complaint_bp.route('/<int:cid>/call-note', methods=['POST'])
@jwt_required()
def add_call_note(cid):
    """
    Record on-site / reporter phone call notes.
    Allowed for assigned staff or administrators.
    Stored into complaint_status_history with author and timestamp.
    """
    user = get_current_user()
    if not user or user.get('role') not in ('staff', 'admin'):
        return api_response(False, 'Access denied. Only assigned staff or administrators can record call notes.', status_code=403)

    complaint = query_db("SELECT * FROM complaints WHERE id = %s", (cid,), one=True)
    if not complaint:
        return api_response(False, 'Complaint not found.', status_code=404)

    if user['role'] == 'staff' and complaint.get('assigned_staff_id') != user['id']:
        return api_response(False, 'Access denied. You can only record call notes on complaints assigned to you.', status_code=403)

    data = request.get_json() or {}
    note = (data.get('call_note') or data.get('note') or '').strip()
    if not note or len(note) < 3:
        return api_response(False, 'Call note must be at least 3 characters.', status_code=400)

    clean_note = re.sub(r'<[^>]*>', '', note).strip()
    formatted_remarks = f"[Call Note] {clean_note}"

    execute_db(
        """
        INSERT INTO complaint_status_history (complaint_id, old_status, new_status, changed_by, remarks, changed_at)
        VALUES (%s, %s, %s, %s, %s, NOW())
        """,
        (cid, complaint['status'], complaint['status'], user['id'], formatted_remarks)
    )

    history = query_db(
        """
        SELECT h.id, h.complaint_id, h.old_status, h.new_status, h.remarks, h.changed_at,
               h.old_status AS from_status, h.new_status AS to_status, h.changed_at AS created_at,
               u.name AS changed_by_name, u.role AS changed_by_role
        FROM complaint_status_history h
        JOIN users u ON h.changed_by = u.id
        WHERE h.complaint_id = %s
        ORDER BY h.changed_at ASC
        """,
        (cid,)
    )

    return api_response(True, 'Call note recorded successfully.', data={'history': history}, status_code=201)


# ---------------------------------------------------------------------
# Admin Workflow Actions: Verify (PUT / POST)
# ---------------------------------------------------------------------

@complaint_bp.route('/<int:cid>/verify', methods=['PUT', 'POST'])
@role_required('admin')
def verify_complaint(cid):
    """Admin verifies a complaint (transition: Reported -> Verified)."""
    admin = get_current_user()
    complaint = query_db("SELECT * FROM complaints WHERE id = %s", (cid,), one=True)
    if not complaint:
        return api_response(False, 'Complaint not found.', status_code=404)

    if complaint['status'] != 'Reported':
        return api_response(False, f"Cannot verify complaint in status '{complaint['status']}'. Must be 'Reported'.", status_code=400)

    data = request.get_json() or {}
    remarks = data.get('remarks', 'Complaint verified by municipal administrator.')

    execute_db(
        "UPDATE complaints SET status = 'Verified', updated_at = NOW() WHERE id = %s",
        (cid,)
    )

    execute_db(
        """
        INSERT INTO complaint_status_history (complaint_id, old_status, new_status, changed_by, remarks, changed_at)
        VALUES (%s, 'Reported', 'Verified', %s, %s, NOW())
        """,
        (cid, admin['id'], remarks)
    )

    complaint['status'] = 'Verified'
    notify_status_change(complaint, 'Verified', remarks=remarks, changed_by_name=admin['name'])

    return api_response(True, f"Complaint {complaint['complaint_code']} has been verified.")

# ---------------------------------------------------------------------
# Admin Workflow Actions: Reject (PUT / POST)
# ---------------------------------------------------------------------

@complaint_bp.route('/<int:cid>/reject', methods=['PUT', 'POST'])
@role_required('admin')
def reject_complaint(cid):
    """Admin rejects a complaint with reason (transition: Reported -> Rejected)."""
    admin = get_current_user()
    complaint = query_db("SELECT * FROM complaints WHERE id = %s", (cid,), one=True)
    if not complaint:
        return api_response(False, 'Complaint not found.', status_code=404)

    if complaint['status'] in ('Resolved', 'Closed', 'Rejected'):
        return api_response(False, f"Cannot reject complaint in '{complaint['status']}' status.", status_code=400)

    data = request.get_json() or {}
    reason = (data.get('reason') or data.get('remarks') or '').strip()
    if not reason:
        return api_response(False, 'A reason is required when rejecting a complaint.', status_code=400)

    execute_db(
        "UPDATE complaints SET status = 'Rejected', resolution_notes = %s, updated_at = NOW() WHERE id = %s",
        (f"Rejected: {reason}", cid)
    )

    execute_db(
        """
        INSERT INTO complaint_status_history (complaint_id, old_status, new_status, changed_by, remarks, changed_at)
        VALUES (%s, %s, 'Rejected', %s, %s, NOW())
        """,
        (cid, complaint['status'], admin['id'], reason)
    )

    complaint['status'] = 'Rejected'
    notify_status_change(complaint, 'Rejected', remarks=reason, changed_by_name=admin['name'])

    return api_response(True, f"Complaint {complaint['complaint_code']} has been rejected.")

# ---------------------------------------------------------------------
# Admin Workflow Actions: Staff Assignment (PUT / POST)
# ---------------------------------------------------------------------

@complaint_bp.route('/<int:cid>/assign', methods=['PUT', 'POST'])
@role_required('admin')
def assign_staff(cid):
    """Assign an eligible municipal staff member and set priority (transition: Verified/Reported -> Assigned)."""
    admin = get_current_user()
    complaint = query_db("SELECT * FROM complaints WHERE id = %s", (cid,), one=True)
    if not complaint:
        return api_response(False, 'Complaint not found.', status_code=404)

    if complaint['status'] in ('Closed', 'Rejected'):
        return api_response(False, f"Cannot assign staff to a {complaint['status']} complaint.", status_code=400)

    data = request.get_json() or {}
    staff_id = data.get('staff_id')
    priority = data.get('priority', complaint.get('priority', 'medium'))
    notes = (data.get('notes') or data.get('remarks') or '').strip()

    if not staff_id:
        return api_response(False, 'Staff ID is required.', status_code=400)

    staff = query_db("SELECT id, name, role FROM users WHERE id = %s AND role = 'staff' AND is_active = 1", (staff_id,), one=True)
    if not staff:
        return api_response(False, 'Selected staff member is invalid or deactivated.', status_code=400)

    if priority not in ('low', 'medium', 'high', 'urgent'):
        priority = 'medium'

    execute_db(
        """
        UPDATE complaints
        SET assigned_staff_id = %s, priority = %s, status = 'Assigned', updated_at = NOW()
        WHERE id = %s
        """,
        (staff['id'], priority, cid)
    )

    history_remarks = f"Assigned to {staff['name']} (Priority: {priority.upper()})."
    if notes:
        history_remarks += f" Instructions: {notes}"

    execute_db(
        """
        INSERT INTO complaint_status_history (complaint_id, old_status, new_status, changed_by, remarks, changed_at)
        VALUES (%s, %s, 'Assigned', %s, %s, NOW())
        """,
        (cid, complaint['status'], admin['id'], history_remarks)
    )

    complaint['assigned_staff_id'] = staff['id']
    complaint['status'] = 'Assigned'
    notify_status_change(complaint, 'Assigned', remarks=notes, changed_by_name=admin['name'])

    return api_response(True, f"Complaint {complaint['complaint_code']} assigned to {staff['name']}.")

# ---------------------------------------------------------------------
# Staff / Admin Status Update: In Progress / Resolved (PUT / POST)
# ---------------------------------------------------------------------

@complaint_bp.route('/<int:cid>/status', methods=['PUT', 'POST'])
@role_required('staff', 'admin')
def update_status(cid):
    """
    Update complaint progress:
    - Transition to 'In Progress' (from 'Assigned' or 'Verified')
    - Transition to 'Resolved' (from 'In Progress' or 'Assigned', with resolution notes)
    """
    user = get_current_user()
    complaint = query_db("SELECT * FROM complaints WHERE id = %s", (cid,), one=True)
    if not complaint:
        return api_response(False, 'Complaint not found.', status_code=404)

    # If caller is staff, enforce assignment ownership
    if user['role'] == 'staff' and complaint['assigned_staff_id'] != user['id']:
        return api_response(False, 'You can only update status for complaints assigned to you.', status_code=403)

    if request.is_json:
        data = request.get_json() or {}
        new_status = data.get('status')
        remarks = (data.get('remarks') or data.get('resolution_notes') or '').strip()
    else:
        new_status = request.form.get('status')
        remarks = (request.form.get('remarks') or request.form.get('resolution_notes') or '').strip()

    if new_status not in ('In Progress', 'Resolved'):
        return api_response(False, "Status must be either 'In Progress' or 'Resolved'.", status_code=400)

    # Valid status transitions check:
    current_status = complaint['status']
    if new_status == 'In Progress' and current_status not in ('Assigned', 'Verified', 'Reported'):
        return api_response(False, f"Cannot transition to 'In Progress' from '{current_status}'.", status_code=400)

    if new_status == 'Resolved' and current_status not in ('In Progress', 'Assigned'):
        return api_response(False, f"Cannot transition to 'Resolved' from '{current_status}'.", status_code=400)

    if new_status == 'Resolved' and not remarks:
        return api_response(False, 'Resolution remarks explaining the completed solution are required.', status_code=400)

    # Handle resolution photo attachment if resolving
    resolution_image_path = None
    if 'resolution_image' in request.files:
        uploaded_file = request.files['resolution_image']
        if uploaded_file and uploaded_file.filename != '':
            try:
                resolution_image_path = save_uploaded_file(uploaded_file, subfolder='resolutions')
            except ValueError as e:
                return api_response(False, str(e), status_code=400)

    if new_status == 'Resolved':
        execute_db(
            """
            UPDATE complaints
            SET status = 'Resolved', resolution_notes = %s, updated_at = NOW()
            WHERE id = %s
            """,
            (remarks, cid)
        )
    else:
        execute_db(
            "UPDATE complaints SET status = 'In Progress', updated_at = NOW() WHERE id = %s",
            (cid,)
        )

    execute_db(
        """
        INSERT INTO complaint_status_history (complaint_id, old_status, new_status, changed_by, remarks, changed_at)
        VALUES (%s, %s, %s, %s, %s, NOW())
        """,
        (cid, current_status, new_status, user['id'], remarks or f"Status updated to {new_status}")
    )

    complaint['status'] = new_status
    notify_status_change(complaint, new_status, remarks=remarks, changed_by_name=user['name'])

    return api_response(True, f"Complaint {complaint['complaint_code']} marked as {new_status}.")

# ---------------------------------------------------------------------
# Admin Workflow Actions: Final Closure (PUT / POST)
# ---------------------------------------------------------------------

@complaint_bp.route('/<int:cid>/close', methods=['PUT', 'POST'])
@role_required('admin')
def close_complaint(cid):
    """Admin formally closes a resolved issue (transition: Resolved -> Closed)."""
    admin = get_current_user()
    complaint = query_db("SELECT * FROM complaints WHERE id = %s", (cid,), one=True)
    if not complaint:
        return api_response(False, 'Complaint not found.', status_code=404)

    if complaint['status'] != 'Resolved':
        return api_response(False, "Only complaints in 'Resolved' status can be formally closed.", status_code=400)

    data = request.get_json() or {}
    closing_remarks = data.get('remarks', 'Problem verified resolved and closed by municipal administration.')

    execute_db(
        "UPDATE complaints SET status = 'Closed', updated_at = NOW() WHERE id = %s",
        (cid,)
    )

    execute_db(
        """
        INSERT INTO complaint_status_history (complaint_id, old_status, new_status, changed_by, remarks, changed_at)
        VALUES (%s, 'Resolved', 'Closed', %s, %s, NOW())
        """,
        (cid, admin['id'], closing_remarks)
    )

    complaint['status'] = 'Closed'
    notify_status_change(complaint, 'Closed', remarks=closing_remarks, changed_by_name=admin['name'])

    return api_response(True, f"Complaint {complaint['complaint_code']} has been successfully closed.")
