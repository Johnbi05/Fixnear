import io
import csv
from datetime import datetime, timedelta
from flask import Blueprint, request, Response
from app.models.db import query_db, execute_db
from app.middleware.auth import role_required
from app.utils.security import hash_password
from app.utils.helpers import api_response
from app.services.notification_service import create_notification
from app.utils.validators import validate_account_payload, validation_error_response

admin_bp = Blueprint('admin', __name__, url_prefix='/api')

# ---------------------------------------------------------------------
# Analytics Summary (GET /api/analytics/summary & /api/admin/analytics)
# ---------------------------------------------------------------------

@admin_bp.route('/analytics/summary', methods=['GET'])
@admin_bp.route('/admin/analytics', methods=['GET'])
@role_required('admin')
def get_analytics_summary():
    """
    Analytics: counts by status, category, monthly trend, average resolution time.
    Also formats data for Recharts components.
    """
    # 1. Counts by Status
    by_status = query_db("""
        SELECT status, COUNT(*) AS count
        FROM complaints
        GROUP BY status
    """)

    # 2. Counts by Category
    by_category = query_db("""
        SELECT cat.name AS category, cat.name, COUNT(c.id) AS count
        FROM categories cat
        LEFT JOIN complaints c ON cat.id = c.category_id
        GROUP BY cat.id, cat.name
        ORDER BY count DESC
    """)

    # 3. Counts by Priority
    by_priority = query_db("""
        SELECT priority, COUNT(*) AS count
        FROM complaints
        GROUP BY priority
    """)

    # 4. Monthly / 7-Day Trend
    trend_data = []
    today = datetime.now().date()
    for i in range(6, -1, -1):
        target_date = today - timedelta(days=i)
        date_str = target_date.strftime('%Y-%m-%d')
        display_label = target_date.strftime('%b %d')

        row = query_db("""
            SELECT COUNT(*) AS count
            FROM complaints
            WHERE DATE(created_at) = %s
        """, (date_str,), one=True)

        trend_data.append({
            'date': display_label,
            'full_date': date_str,
            'complaints': row['count'] if row else 0
        })

    # 5. Average Resolution Time (in hours)
    # Estimated from Resolved / Closed complaints
    res_rows = query_db("""
        SELECT created_at, updated_at
        FROM complaints
        WHERE status IN ('Resolved', 'Closed')
    """)
    total_hours = 0
    count_resolved = 0
    for r in res_rows:
        if r.get('created_at') and r.get('updated_at'):
            try:
                c_at = r['created_at'] if isinstance(r['created_at'], datetime) else datetime.fromisoformat(str(r['created_at']))
                u_at = r['updated_at'] if isinstance(r['updated_at'], datetime) else datetime.fromisoformat(str(r['updated_at']))
                diff = (u_at - c_at).total_seconds() / 3600.0
                if diff >= 0:
                    total_hours += diff
                    count_resolved += 1
            except Exception:
                pass
    avg_resolution_hours = round(total_hours / count_resolved, 1) if count_resolved > 0 else 24.0

    # 6. Staff Workload
    staff_workload = query_db("""
        SELECT u.id, u.name AS staff_name, u.name AS full_name,
               COUNT(c.id) AS total_assigned,
               SUM(CASE WHEN c.status = 'In Progress' THEN 1 ELSE 0 END) AS in_progress,
               SUM(CASE WHEN c.status IN ('Resolved', 'Closed') THEN 1 ELSE 0 END) AS resolved
        FROM users u
        LEFT JOIN complaints c ON u.id = c.assigned_staff_id
        WHERE u.role = 'staff' AND u.is_active = 1
        GROUP BY u.id, u.name
        ORDER BY total_assigned DESC
    """)

    return api_response(True, 'Analytics summary retrieved.', data={
        'by_status': by_status,
        'by_category': by_category,
        'by_priority': by_priority,
        'trend_7_days': trend_data,
        'monthly_trend': trend_data,
        'average_resolution_hours': avg_resolution_hours,
        'staff_workload': staff_workload
    })

# ---------------------------------------------------------------------
# Admin Dashboard KPIs (GET /api/admin/dashboard)
# ---------------------------------------------------------------------

@admin_bp.route('/admin/dashboard', methods=['GET'])
@role_required('admin')
def get_dashboard_kpis():
    """System-wide operational indicators and lifecycle counters."""
    total = query_db("SELECT COUNT(*) AS c FROM complaints", one=True)['c']
    reported = query_db("SELECT COUNT(*) AS c FROM complaints WHERE status = 'Reported'", one=True)['c']
    verified = query_db("SELECT COUNT(*) AS c FROM complaints WHERE status = 'Verified'", one=True)['c']
    assigned = query_db("SELECT COUNT(*) AS c FROM complaints WHERE status = 'Assigned'", one=True)['c']
    in_progress = query_db("SELECT COUNT(*) AS c FROM complaints WHERE status = 'In Progress'", one=True)['c']
    resolved = query_db("SELECT COUNT(*) AS c FROM complaints WHERE status = 'Resolved'", one=True)['c']
    closed = query_db("SELECT COUNT(*) AS c FROM complaints WHERE status = 'Closed'", one=True)['c']
    rejected = query_db("SELECT COUNT(*) AS c FROM complaints WHERE status = 'Rejected'", one=True)['c']
    duplicates = query_db("SELECT COUNT(*) AS c FROM complaints WHERE duplicate_of IS NOT NULL", one=True)['c']

    citizens = query_db("SELECT COUNT(*) AS c FROM users WHERE role = 'citizen' AND is_active = 1", one=True)['c']
    staff_count = query_db("SELECT COUNT(*) AS c FROM users WHERE role = 'staff' AND is_active = 1", one=True)['c']

    return api_response(True, 'Admin KPIs calculated.', data={
        'total': total,
        'reported': reported,
        'verified': verified,
        'assigned': assigned,
        'in_progress': in_progress,
        'resolved': resolved,
        'closed': closed,
        'rejected': rejected,
        'potential_duplicates': duplicates,
        'active_citizens': citizens,
        'active_staff': staff_count
    })

# ---------------------------------------------------------------------
# User Management (GET/PUT/DELETE /api/users & /api/admin/users)
# ---------------------------------------------------------------------

@admin_bp.route('/users', methods=['GET'])
@admin_bp.route('/admin/users', methods=['GET'])
@role_required('admin')
def list_users():
    """List users filtered by role with active status and approval status."""
    role = request.args.get('role', 'all')
    approval_status = request.args.get('approval_status', '').strip().lower()
    q = request.args.get('q', '').strip()

    where = []
    params = []

    if role and role != 'all':
        where.append("role = %s")
        params.append(role)

    if approval_status and approval_status != 'all':
        where.append("approval_status = %s")
        params.append(approval_status)

    if q:
        where.append("(name LIKE %s OR email LIKE %s OR phone LIKE %s)")
        term = f"%{q}%"
        params.extend([term, term, term])

    where_sql = f"WHERE {' AND '.join(where)}" if where else ""
    users = query_db(
        f"""
        SELECT id, name, name AS full_name, email, phone, role, approval_status, department, is_active, created_at
        FROM users {where_sql}
        ORDER BY id DESC
        """,
        tuple(params)
    )

    return api_response(True, 'Users list loaded.', data=users)

@admin_bp.route('/admin/limits', methods=['GET'])
@role_required('admin')
def get_account_limits():
    """
    Retrieve system account limits and current active/pending counts.
    """
    from flask import current_app
    max_citizens = current_app.config.get('MAX_CITIZENS', 20)
    max_staff = current_app.config.get('MAX_STAFF', 10)
    max_admins = current_app.config.get('MAX_ADMINS', 2)
    max_pending_staff = current_app.config.get('MAX_PENDING_STAFF', 10)

    active_citizens = query_db(
        "SELECT COUNT(*) AS count FROM users WHERE role = 'citizen' AND is_active = 1",
        one=True
    )['count']

    active_staff = query_db(
        "SELECT COUNT(*) AS count FROM users WHERE role = 'staff' AND approval_status = 'approved' AND is_active = 1",
        one=True
    )['count']

    pending_staff = query_db(
        "SELECT COUNT(*) AS count FROM users WHERE role = 'staff' AND approval_status = 'pending'",
        one=True
    )['count']

    active_admins = query_db(
        "SELECT COUNT(*) AS count FROM users WHERE role = 'admin' AND is_active = 1",
        one=True
    )['count']

    return api_response(True, 'Account limits and metrics retrieved.', data={
        'citizens': {
            'active': active_citizens,
            'max': max_citizens,
            'remaining': max(0, max_citizens - active_citizens),
            'is_full': active_citizens >= max_citizens
        },
        'staff': {
            'active': active_staff,
            'pending': pending_staff,
            'max': max_staff,
            'remaining': max(0, max_staff - active_staff),
            'is_full': active_staff >= max_staff
        },
        'admins': {
            'active': active_admins,
            'max': max_admins,
            'remaining': max(0, max_admins - active_admins),
            'is_full': active_admins >= max_admins
        },
        'limits': {
            'MAX_CITIZENS': max_citizens,
            'MAX_STAFF': max_staff,
            'MAX_ADMINS': max_admins,
            'MAX_PENDING_STAFF': max_pending_staff
        }
    })

@admin_bp.route('/admin/staff/pending', methods=['GET'])
@role_required('admin')
def get_pending_staff():
    """Retrieve all pending staff account registration requests."""
    rows = query_db("""
        SELECT id, name, name AS full_name, email, phone, role, approval_status, department, created_at
        FROM users
        WHERE role = 'staff' AND approval_status = 'pending'
        ORDER BY created_at ASC
    """)
    return api_response(True, 'Pending staff requests retrieved.', data={
        'pending_staff': rows,
        'count': len(rows)
    })

@admin_bp.route('/admin/staff/<int:uid>/approve', methods=['PUT', 'POST'])
@role_required('admin')
def approve_staff(uid):
    """
    Approve a pending staff registration request.
    Enforces MAX_STAFF cap on approved active staff.
    """
    from flask import current_app
    user = query_db("SELECT id, name, email, role, approval_status, is_active FROM users WHERE id = %s", (uid,), one=True)
    if not user:
        return api_response(False, 'User account not found.', status_code=404)

    if user['role'] != 'staff':
        return api_response(False, 'Specified user is not a staff account.', status_code=400)

    # Check MAX_STAFF limit
    max_staff = current_app.config.get('MAX_STAFF', 10)
    active_count = query_db(
        "SELECT COUNT(*) AS count FROM users WHERE role = 'staff' AND approval_status = 'approved' AND is_active = 1",
        one=True
    )['count']

    if active_count >= max_staff:
        return api_response(
            False,
            f"Cannot approve staff: Active staff limit reached ({active_count}/{max_staff}).",
            status_code=409
        )

    execute_db("UPDATE users SET approval_status = 'approved', is_active = 1 WHERE id = %s", (uid,))

    # Create in-app notification for the user (idempotent with event_key)
    create_notification(
        uid,
        "Your staff account has been approved by municipal administration. You can now sign in.",
        event_key=f"staff_approval:{uid}:approved"
    )

    return api_response(True, f"Staff account for {user['name']} has been approved and activated.")

@admin_bp.route('/admin/staff/<int:uid>/reject', methods=['PUT', 'POST'])
@role_required('admin')
def reject_staff(uid):
    """
    Reject a pending staff registration request.
    Sets approval_status to 'rejected' and is_active to 0.
    """
    user = query_db("SELECT id, name, role FROM users WHERE id = %s", (uid,), one=True)
    if not user:
        return api_response(False, 'User account not found.', status_code=404)

    if user['role'] != 'staff':
        return api_response(False, 'Specified user is not a staff account.', status_code=400)

    execute_db("UPDATE users SET approval_status = 'rejected', is_active = 0 WHERE id = %s", (uid,))

    # Create in-app notification for the user (idempotent with event_key)
    create_notification(
        uid,
        "Your staff account request was rejected by municipal administration.",
        event_key=f"staff_approval:{uid}:rejected"
    )

    return api_response(True, f"Staff request for {user['name']} has been rejected.")

@admin_bp.route('/users/<int:uid>', methods=['PUT'])
@admin_bp.route('/admin/users/<int:uid>', methods=['PUT'])
@role_required('admin')
def update_user(uid):
    """Admin updates user profile or status."""
    user = query_db("SELECT id, name, role, is_active FROM users WHERE id = %s", (uid,), one=True)
    if not user:
        return api_response(False, 'User not found.', status_code=404)

    data = request.get_json() or {}
    name = (data.get('name') or data.get('full_name') or '').strip()
    phone = data.get('phone', '').strip()
    role = data.get('role')
    is_active = data.get('is_active')

    updates = []
    params = []

    if name:
        updates.append("name = %s")
        params.append(name)
    if phone:
        updates.append("phone = %s")
        params.append(phone)
    if role in ('citizen', 'staff', 'admin'):
        updates.append("role = %s")
        params.append(role)
    if is_active is not None:
        updates.append("is_active = %s")
        params.append(1 if is_active else 0)

    if updates:
        params.append(uid)
        execute_db(f"UPDATE users SET {', '.join(updates)} WHERE id = %s", tuple(params))

    updated = query_db("SELECT id, name, name AS full_name, email, phone, role, is_active FROM users WHERE id = %s", (uid,), one=True)
    return api_response(True, 'User updated.', data=updated)

@admin_bp.route('/users/<int:uid>', methods=['DELETE'])
@admin_bp.route('/admin/users/<int:uid>', methods=['DELETE'])
@role_required('admin')
def delete_user(uid):
    """Deactivate or remove user account."""
    user = query_db("SELECT id, name, role FROM users WHERE id = %s", (uid,), one=True)
    if not user:
        return api_response(False, 'User not found.', status_code=404)

    execute_db("UPDATE users SET is_active = 0 WHERE id = %s", (uid,))
    return api_response(True, f"User {user['name']} has been deactivated.")

@admin_bp.route('/admin/users/<int:uid>/toggle-active', methods=['PUT', 'POST'])
@role_required('admin')
def toggle_user_active(uid):
    """Activate or deactivate user account."""
    user = query_db("SELECT id, is_active, role FROM users WHERE id = %s", (uid,), one=True)
    if not user:
        return api_response(False, 'User not found.', status_code=404)

    new_state = 0 if user['is_active'] else 1
    execute_db("UPDATE users SET is_active = %s WHERE id = %s", (new_state, uid))
    status_label = "activated" if new_state else "deactivated"
    return api_response(True, f"User account has been {status_label}.")

# ---------------------------------------------------------------------
# Staff Creation (POST /api/staff & /api/admin/users)
# ---------------------------------------------------------------------

@admin_bp.route('/staff', methods=['POST'])
@admin_bp.route('/admin/users', methods=['POST'])
@role_required('admin')
def create_staff_or_admin():
    """
    Administrator creates a new Staff (or Admin) user account.
    """
    data = request.get_json() or {}
    role = data.get('role', 'staff')

    if role not in ('staff', 'admin'):
        return api_response(False, "Permitted created roles are 'staff' and 'admin'.", status_code=400)

    is_valid, sanitized, err_resp = validate_account_payload(data, role=role, is_new_account=True)
    if not is_valid:
        return validation_error_response(err_resp)

    department = (data.get('department') or data.get('category') or ('Roads & Streetlights' if role == 'staff' else 'Administration')).strip()
    hashed = hash_password(sanitized['password'])
    res = execute_db(
        """
        INSERT INTO users (name, email, password_hash, phone, role, approval_status, department, is_active, created_at)
        VALUES (%s, %s, %s, %s, %s, 'approved', %s, 1, NOW())
        """,
        (sanitized['name'], sanitized['email'], hashed, sanitized['phone'], role, department)
    )

    new_user = query_db(
        "SELECT id, name, name AS full_name, email, phone, role, approval_status, department, is_active, created_at FROM users WHERE id = %s",
        (res['lastrowid'],),
        one=True
    )
    return api_response(True, f"New {role} account created successfully.", data=new_user, status_code=201)

# ---------------------------------------------------------------------
# Category Management
# ---------------------------------------------------------------------

@admin_bp.route('/admin/categories', methods=['GET'])
@role_required('admin')
def list_categories():
    """List all categories including complaint counts."""
    categories = query_db("""
        SELECT cat.id, cat.name, cat.description, cat.created_at,
               COUNT(c.id) AS complaint_count
        FROM categories cat
        LEFT JOIN complaints c ON cat.id = c.category_id
        GROUP BY cat.id, cat.name, cat.description, cat.created_at
        ORDER BY cat.name ASC
    """)
    for c in categories:
        c['default_priority'] = 'medium'
        c['is_active'] = 1
    return api_response(True, 'Categories retrieved.', data=categories)

@admin_bp.route('/admin/categories', methods=['POST'])
@role_required('admin')
def add_category():
    """Add a new civic problem category."""
    data = request.get_json() or {}
    name = data.get('name', '').strip()
    description = data.get('description', '').strip()

    if not name:
        return api_response(False, 'Category name is required.', status_code=400)

    existing = query_db("SELECT id FROM categories WHERE name = %s", (name,), one=True)
    if existing:
        return api_response(False, 'A category with this name already exists.', status_code=409)

    res = execute_db(
        "INSERT INTO categories (name, description, created_at) VALUES (%s, %s, NOW())",
        (name, description or None)
    )
    created = query_db("SELECT * FROM categories WHERE id = %s", (res['lastrowid'],), one=True)
    created['default_priority'] = 'medium'
    created['is_active'] = 1
    return api_response(True, 'Category created.', data=created, status_code=201)

@admin_bp.route('/admin/categories/<int:cat_id>', methods=['PUT'])
@role_required('admin')
def update_category(cat_id):
    """Update category properties."""
    cat = query_db("SELECT id FROM categories WHERE id = %s", (cat_id,), one=True)
    if not cat:
        return api_response(False, 'Category not found.', status_code=404)

    data = request.get_json() or {}
    name = data.get('name', '').strip()
    description = data.get('description', '').strip()

    updates = []
    params = []

    if name:
        updates.append("name = %s")
        params.append(name)
    if description is not None:
        updates.append("description = %s")
        params.append(description)

    if updates:
        params.append(cat_id)
        execute_db(f"UPDATE categories SET {', '.join(updates)} WHERE id = %s", tuple(params))

    updated = query_db("SELECT * FROM categories WHERE id = %s", (cat_id,), one=True)
    updated['default_priority'] = 'medium'
    updated['is_active'] = 1
    return api_response(True, 'Category updated.', data=updated)

# ---------------------------------------------------------------------
# CSV Export for Municipal Reports
# ---------------------------------------------------------------------

@admin_bp.route('/admin/export/csv', methods=['GET'])
@role_required('admin')
def export_complaints_csv():
    """Generate an authorized CSV export of complaints for administrative reporting."""
    status = request.args.get('status', '').strip()
    category_id = request.args.get('category_id', '').strip()

    where = []
    params = []

    if status and status.lower() != 'all':
        where.append("c.status = %s")
        params.append(status)
    if category_id and category_id.lower() != 'all':
        where.append("c.category_id = %s")
        params.append(category_id)

    where_sql = f"WHERE {' AND '.join(where)}" if where else ""

    rows = query_db(f"""
        SELECT c.complaint_code, c.title, cat.name AS category, citizen.name AS citizen_name,
               c.location_text, c.status, c.priority, staff.name AS assigned_staff,
               c.created_at, c.updated_at, c.resolution_notes
        FROM complaints c
        JOIN categories cat ON c.category_id = cat.id
        JOIN users citizen ON c.user_id = citizen.id
        LEFT JOIN users staff ON c.assigned_staff_id = staff.id
        {where_sql}
        ORDER BY c.id DESC
    """, tuple(params))

    si = io.StringIO()
    cw = csv.writer(si)
    cw.writerow([
        'Complaint ID', 'Title', 'Category', 'Citizen Name',
        'Location', 'Status', 'Priority', 'Assigned Staff',
        'Date Reported', 'Last Updated', 'Resolution Notes'
    ])

    for r in rows:
        cw.writerow([
            r['complaint_code'],
            r['title'],
            r['category'],
            r['citizen_name'],
            r['location_text'],
            r['status'],
            r['priority'],
            r['assigned_staff'] or 'Unassigned',
            str(r['created_at']) if r.get('created_at') else '',
            str(r['updated_at']) if r.get('updated_at') else '',
            r.get('resolution_notes') or ''
        ])

    output = si.getvalue()
    si.close()

    filename = f"fixnear_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    return Response(
        output,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment;filename={filename}"}
    )
