from flask import Blueprint, request
from app.models.db import query_db
from app.middleware.auth import role_required, get_current_user
from app.utils.helpers import api_response

staff_bp = Blueprint('staff', __name__, url_prefix='/api/staff')

@staff_bp.route('/complaints', methods=['GET'])
@role_required('staff')
def get_staff_assigned_complaints():
    """Retrieve all complaints assigned to the currently authenticated staff technician."""
    user = get_current_user()
    status = request.args.get('status', '').strip()
    q = request.args.get('q', '').strip()

    where = ["c.assigned_staff_id = %s"]
    params = [user['id']]

    if status and status.lower() != 'all':
        where.append("c.status = %s")
        params.append(status)

    if q:
        where.append("(c.complaint_code LIKE %s OR c.title LIKE %s OR c.location_text LIKE %s)")
        search_term = f"%{q}%"
        params.extend([search_term, search_term, search_term])

    where_sql = f"WHERE {' AND '.join(where)}"

    rows = query_db(f"""
        SELECT c.*, c.user_id AS citizen_id, c.location_text AS address,
               c.resolution_notes AS resolution_remarks,
               cat.name AS category_name,
               citizen.name AS citizen_name, citizen.name AS full_name,
               citizen.phone AS citizen_phone
        FROM complaints c
        JOIN categories cat ON c.category_id = cat.id
        JOIN users citizen ON c.user_id = citizen.id
        {where_sql}
        ORDER BY c.created_at DESC
    """, tuple(params))

    return api_response(True, 'Assigned complaints retrieved.', data={
        'complaints': rows,
        'total': len(rows)
    })

