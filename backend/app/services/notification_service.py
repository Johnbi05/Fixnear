from app.models.db import execute_db, query_db

def create_notification(user_id: int, message: str, complaint_id: int = None, event_key: str = None):
    """
    Insert a single notification record for a specific user into notifications table.
    Enforces uniqueness on event_key so repeat events are safely ignored.
    """
    if not user_id:
        return None

    # 1. Pre-check event_key to avoid redundant database calls
    if event_key:
        existing = query_db(
            "SELECT id FROM notifications WHERE event_key = %s",
            (event_key,),
            one=True
        )
        if existing:
            return existing['id']

    # 2. Insert with event_key, handling any concurrent unique key constraint
    try:
        res = execute_db(
            """
            INSERT INTO notifications (user_id, complaint_id, message, event_key, is_read, created_at)
            VALUES (%s, %s, %s, %s, 0, NOW())
            """,
            (user_id, complaint_id, message, event_key)
        )
        return res.get('lastrowid')
    except Exception as e:
        err_str = str(e).upper()
        if 'UNIQUE' in err_str or 'DUPLICATE' in err_str:
            if event_key:
                existing = query_db("SELECT id FROM notifications WHERE event_key = %s", (event_key,), one=True)
                return existing['id'] if existing else None
        raise

def notify_admins(message: str, complaint_id: int = None, event_prefix: str = None):
    """Broadcast an event notification to all active municipal administrators."""
    admins = query_db("SELECT id FROM users WHERE role = 'admin' AND is_active = 1")
    for admin in admins:
        admin_key = f"{event_prefix}:admin:{admin['id']}" if event_prefix else None
        create_notification(admin['id'], message, complaint_id=complaint_id, event_key=admin_key)

def notify_status_change(complaint, new_status: str, remarks: str = None, changed_by_name: str = None):
    """
    Single unified dispatch helper called once per status change.
    Enforces deterministic event_key per recipient so duplicate events are impossible.
    """
    code = complaint.get('complaint_code', 'Complaint')
    user_id = complaint.get('user_id') or complaint.get('citizen_id')
    staff_id = complaint.get('assigned_staff_id')
    cid = complaint.get('id')
    title = complaint.get('title', 'Civic Issue')

    if not cid:
        return

    citizen_event_key = f"complaint:{cid}:{new_status}:{user_id}"

    if new_status == 'Reported':
        create_notification(
            user_id,
            f"Your complaint '{title}' has been registered with reference ID {code}.",
            complaint_id=cid,
            event_key=citizen_event_key
        )
        notify_admins(
            f"New complaint {code} submitted: '{title}' at {complaint.get('location_text') or complaint.get('address')}.",
            complaint_id=cid,
            event_prefix=f"complaint:{cid}:{new_status}"
        )

    elif new_status == 'Verified':
        create_notification(
            user_id,
            f"Your complaint {code} has been verified by the municipal authority.",
            complaint_id=cid,
            event_key=citizen_event_key
        )

    elif new_status == 'Rejected':
        reason_msg = f" Reason: {remarks}" if remarks else ""
        create_notification(
            user_id,
            f"Your complaint {code} could not be verified by the municipal authority.{reason_msg}",
            complaint_id=cid,
            event_key=citizen_event_key
        )

    elif new_status == 'Assigned':
        create_notification(
            user_id,
            f"Staff has been assigned to inspect and resolve your complaint {code}.",
            complaint_id=cid,
            event_key=citizen_event_key
        )
        if staff_id:
            create_notification(
                staff_id,
                f"You have been assigned to resolve complaint {code} ('{title}').",
                complaint_id=cid,
                event_key=f"complaint:{cid}:{new_status}:{staff_id}"
            )

    elif new_status == 'In Progress':
        remark_text = f" Note: {remarks}" if remarks else ""
        create_notification(
            user_id,
            f"Work is actively in progress on complaint {code}.{remark_text}",
            complaint_id=cid,
            event_key=citizen_event_key
        )

    elif new_status == 'Resolved':
        remark_text = f" Resolution note: {remarks}" if remarks else ""
        create_notification(
            user_id,
            f"Complaint {code} has been marked as Resolved by staff!{remark_text}",
            complaint_id=cid,
            event_key=citizen_event_key
        )
        notify_admins(
            f"Complaint {code} has been marked as Resolved by {changed_by_name or 'staff'}.",
            complaint_id=cid,
            event_prefix=f"complaint:{cid}:{new_status}"
        )

    elif new_status == 'Closed':
        remark_text = f" Remarks: {remarks}" if remarks else ""
        create_notification(
            user_id,
            f"Your complaint {code} has been formally closed by municipal administration.{remark_text}",
            complaint_id=cid,
            event_key=citizen_event_key
        )
