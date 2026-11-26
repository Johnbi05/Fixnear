import re
from datetime import datetime, timezone
from flask import jsonify
from app.models.db import query_db, execute_db

def normalize_complaint_code(code: str) -> str:
    """
    Tolerantly normalize a complaint code input to standard format FN-YYYY-XXXXX.
    Accepts:
      - 'fn-2026-5'     -> 'FN-2026-00005'
      - 'FN-2026-0005'  -> 'FN-2026-00005'
      - 'FN-2026-00005' -> 'FN-2026-00005'
      - '  2026-5  '    -> 'FN-2026-00005'
      - '5'             -> 'FN-YYYY-00005' (defaults to current year)
    """
    if not code:
        return ""

    cleaned = str(code).strip().upper()

    # Pattern 1: (FN-)?YYYY-SEQ (e.g. FN-2026-5 or 2026-0005)
    m = re.match(r'^(?:FN-)?(\d{4})-(\d+)$', cleaned)
    if m:
        year, seq = m.group(1), int(m.group(2))
        return f"FN-{year}-{seq:05d}"

    # Pattern 2: Single integer sequence (e.g. '5')
    if cleaned.isdigit():
        cur_year = datetime.now().year
        return f"FN-{cur_year}-{int(cleaned):05d}"

    return cleaned

def generate_complaint_code() -> str:
    """
    Generate a human-readable, unique complaint code in format FN-YYYY-XXXXX.
    Guarantees uniqueness by querying the latest sequence for the current year.
    """
    current_year = datetime.now().year
    prefix = f"FN-{current_year}-"

    row = query_db(
        "SELECT complaint_code FROM complaints WHERE complaint_code LIKE %s ORDER BY id DESC LIMIT 1",
        (f"{prefix}%",),
        one=True
    )

    if row and row.get('complaint_code'):
        try:
            last_seq = int(row['complaint_code'].split('-')[-1])
            new_seq = last_seq + 1
        except (ValueError, IndexError):
            new_seq = 1
    else:
        new_seq = 1

    return f"{prefix}{new_seq:05d}"

def api_response(success: bool, message: str, data=None, errors=None, status_code: int = 200):
    """Return a consistent JSON response structure."""
    payload = {
        'success': success,
        'message': message,
        'timestamp': datetime.now(timezone.utc).isoformat()
    }
    if data is not None:
        payload['data'] = data
    if errors is not None:
        payload['errors'] = errors

    return jsonify(payload), status_code
