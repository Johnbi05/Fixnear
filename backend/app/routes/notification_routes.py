import math
from flask import Blueprint, request
from flask_jwt_extended import jwt_required
from app.models.db import query_db, execute_db
from app.middleware.auth import get_current_user
from app.utils.helpers import api_response

notification_bp = Blueprint('notifications', __name__, url_prefix='/api/notifications')

@notification_bp.route('', methods=['GET'])
@jwt_required()
def get_user_notifications():
    """
    Retrieve logged-in user notifications and unread counter.
    Returns newest notifications first, with pagination and accurate unread count.
    """
    user = get_current_user()
    if not user:
        return api_response(False, 'User not found.', status_code=401)

    page = max(1, request.args.get('page', default=1, type=int))
    per_page = min(100, max(1, request.args.get('per_page', default=20, type=int)))
    offset = (page - 1) * per_page

    total_row = query_db(
        "SELECT COUNT(*) AS total FROM notifications WHERE user_id = %s",
        (user['id'],),
        one=True
    )
    total = total_row['total'] if total_row else 0

    notifications = query_db(
        """
        SELECT n.id, n.user_id, n.complaint_id, n.message, n.event_key, n.is_read, n.created_at,
               c.complaint_code, c.title AS complaint_title
        FROM notifications n
        LEFT JOIN complaints c ON n.complaint_id = c.id
        WHERE n.user_id = %s
        ORDER BY n.id DESC, n.created_at DESC
        LIMIT %s OFFSET %s
        """,
        (user['id'], per_page, offset)
    )

    for notif in notifications:
        notif['title'] = notif.get('complaint_code') or 'Notification'
        notif['type'] = 'status_update'

    unread_row = query_db(
        "SELECT COUNT(*) AS unread FROM notifications WHERE user_id = %s AND is_read = 0",
        (user['id'],),
        one=True
    )
    unread_count = unread_row['unread'] if unread_row else 0

    return api_response(True, 'Notifications retrieved.', data={
        'notifications': notifications,
        'unread_count': unread_count,
        'pagination': {
            'page': page,
            'per_page': per_page,
            'total': total,
            'total_pages': math.ceil(total / per_page) if per_page else 1
        }
    })

@notification_bp.route('/<int:nid>/read', methods=['PUT', 'POST'])
@jwt_required()
def mark_read(nid):
    """Mark a specific notification as read."""
    user = get_current_user()
    execute_db("UPDATE notifications SET is_read = 1 WHERE id = %s AND user_id = %s", (nid, user['id']))
    return api_response(True, 'Notification marked as read.')

@notification_bp.route('/read-all', methods=['PUT', 'POST'])
@jwt_required()
def mark_all_read():
    """Mark all notifications for the authenticated user as read."""
    user = get_current_user()
    execute_db("UPDATE notifications SET is_read = 1 WHERE user_id = %s", (user['id'],))
    return api_response(True, 'All notifications marked as read.')
