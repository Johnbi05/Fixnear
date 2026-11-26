from functools import wraps
from flask import g, jsonify
from flask_jwt_extended import verify_jwt_in_request, get_jwt, get_jwt_identity
from app.models.db import query_db

def is_token_revoked(jwt_header, jwt_payload) -> bool:
    """
    Check if the incoming JWT has been revoked via the server-side blocklist table.
    Enforces immediate token invalidation on user logout.
    """
    jti = jwt_payload.get('jti')
    if not jti:
        return False
    row = query_db("SELECT id FROM revoked_tokens WHERE jti = %s", (jti,), one=True)
    return row is not None

def get_current_user():
    """Retrieve full active user object from database corresponding to current JWT identity."""
    user_id = get_jwt_identity()
    if not user_id:
        return None
    try:
        uid = int(user_id)
    except (ValueError, TypeError):
        uid = user_id

    if 'current_user' not in g or getattr(g, 'current_user_id', None) != uid:
        user = query_db(
            "SELECT id, name, email, phone, role, approval_status, department, is_active, created_at FROM users WHERE id = %s",
            (uid,),
            one=True
        )
        if user and not user.get('is_active', 1):
            return None
        if user:
            # Provide backward-compatibility alias full_name
            user['full_name'] = user.get('name')
        g.current_user = user
        g.current_user_id = uid
    return g.current_user

def role_required(*allowed_roles):
    """
    Decorator to enforce Role-Based Access Control (RBAC).
    Extracts identity from JWT, queries verified user record from database,
    and ensures user has one of the allowed roles.
    """
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            try:
                verify_jwt_in_request()
            except Exception as e:
                return jsonify({
                    'success': False,
                    'message': 'Authentication required. Missing, invalid, or expired token.',
                    'error': str(e)
                }), 401

            user = get_current_user()
            if not user:
                return jsonify({
                    'success': False,
                    'message': 'User account not found or deactivated.'
                }), 401

            user_role = (user.get('role') or '').strip().lower()
            normalized_allowed = [r.strip().lower() for r in allowed_roles]
            if user_role not in normalized_allowed:
                return jsonify({
                    'success': False,
                    'message': f'Access forbidden: Role [{user_role}] is not authorized for this resource.',
                    'required_roles': list(allowed_roles)
                }), 403

            return fn(*args, **kwargs)
        return wrapper
    return decorator

