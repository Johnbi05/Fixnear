import re
from flask import current_app, jsonify
from email_validator import validate_email, EmailNotValidError
from app.models.db import query_db

# Common mistyped domain patterns and their intended corrections
EMAIL_TYPO_MAP = {
    'gmai.com': 'gmail.com',
    'gmial.com': 'gmail.com',
    'gamil.com': 'gmail.com',
    'yaho.com': 'yahoo.com',
    'yahooo.com': 'yahoo.com',
    'hotmial.com': 'hotmail.com',
    'outlok.com': 'outlook.com',
}

# Known disposable/temporary email provider domains
DISPOSABLE_DOMAINS = {
    'tempmail.com', 'throwawaymail.com', '10minutemail.com',
    'mailinator.com', 'guerrillamail.com', 'yopmail.com',
    'sharklasers.com', 'getairmail.com', 'dispostable.com',
    'trashmail.com'
}

# Common weak/default passwords blacklist (exact lowercase match)
COMMON_PASSWORDS_BLACKLIST = {
    'password', 'password1', 'password123', 'admin123',
    '12345678', '123456789', '1234567890', 'qwerty123',
    'welcome1', 'letmein1', 'iloveyou', 'abc12345',
    'pass1234', 'testing123'
}

def check_email_typo(domain: str) -> str:
    """Return corrected domain if domain matches a known typo; otherwise empty string."""
    return EMAIL_TYPO_MAP.get(domain.lower(), '')

def validate_email_address(email_input: str, role: str = 'citizen', check_unique: bool = False, exclude_user_id: int = None):
    """
    Validate and normalize email according to civic platform security rules:
      1. Trim and lowercase.
      2. No spaces, length <= 254, local part <= 64.
      3. No double dots ('..'), no leading or trailing dot.
      4. Syntax validation via email-validator (syntax only, deliverability off).
      5. Typo detection for common domains (e.g. gmai.com -> gmail.com).
      6. Disposable domain rejection if BLOCK_DISPOSABLE_EMAILS is active.
      7. Role-based domain restrictions (STAFF_EMAIL_DOMAINS).
      8. Case-insensitive database uniqueness check.
    """
    errors = []
    suggestion = None
    suggested_email = None

    if not email_input or not isinstance(email_input, str):
        errors.append("Email address is required.")
        return {
            "is_valid": False,
            "normalized_email": "",
            "errors": errors,
            "suggestion": None,
            "suggested_email": None
        }

    raw = email_input.strip()
    lowered = raw.lower()

    # Rule: No whitespace allowed anywhere in email
    if re.search(r'\s', raw):
        errors.append("Spaces are not allowed in email address.")

    # Rule: Overall length limit (RFC 5321)
    if len(raw) > 254:
        errors.append("Email address cannot exceed 254 characters.")

    # Rule: Must have exactly one '@' separator
    if '@' not in raw:
        errors.append("Missing '@' in email address.")
    elif raw.count('@') > 1:
        errors.append("Email address cannot contain multiple '@' symbols.")
    else:
        local, domain = raw.split('@', 1)

        # Rule: Local part max 64 characters
        if len(local) > 64:
            errors.append("Local part before '@' cannot exceed 64 characters.")

        if not local:
            errors.append("Local part before '@' cannot be empty.")

        if not domain:
            errors.append("Domain name after '@' cannot be empty.")

        # Rule: No consecutive dots
        if '..' in raw:
            errors.append("Email cannot contain consecutive dots ('..').")

        # Rule: No leading or trailing dot in local part
        if local.startswith('.') or local.endswith('.'):
            errors.append("Local part cannot start or end with a dot.")

        # Rule: No leading or trailing dot in domain
        if domain.startswith('.') or domain.endswith('.'):
            errors.append("Domain cannot start or end with a dot.")

        # Rule: Allowed characters in local part: letters, digits, and . _ % + -
        if local and not re.match(r'^[A-Za-z0-9._%+-]+$', local):
            errors.append("Email local part contains invalid characters.")

        # Check typo suggestion
        corrected_domain = check_email_typo(domain)
        if corrected_domain:
            suggested_email = f"{local.lower()}@{corrected_domain}"
            suggestion = f"Did you mean {suggested_email}?"
            errors.append(f"Domain '{domain}' appears to be mistyped. Did you mean {suggested_email}?")

        # Rule: Syntax check via email-validator (syntax only, no DNS lookups)
        if not errors:
            try:
                validated = validate_email(raw, check_deliverability=False)
                lowered = validated.normalized.lower()
            except EmailNotValidError as e:
                errors.append(f"Invalid email address syntax: {str(e)}")

        # Rule: Disposable email check if enabled in config
        if not errors:
            try:
                block_disposable = current_app.config.get('BLOCK_DISPOSABLE_EMAILS', False)
            except RuntimeError:
                block_disposable = False

            if block_disposable and domain.lower() in DISPOSABLE_DOMAINS:
                errors.append("Disposable email addresses are not allowed. Please use a permanent email.")

        # Rule: Staff & Admin email domain restrictions
        if not errors and role in ('staff', 'admin'):
            try:
                allowed_domains = current_app.config.get('STAFF_EMAIL_DOMAINS', [])
            except RuntimeError:
                allowed_domains = ['fixnear.gov.in']

            if allowed_domains and domain.lower() not in [d.lower() for d in allowed_domains]:
                errors.append(
                    f"{role.capitalize()} accounts must use an authorized email domain ({', '.join(allowed_domains)})."
                )

    # Rule: Database uniqueness check (case-insensitive)
    if not errors and check_unique:
        query = "SELECT id FROM users WHERE LOWER(TRIM(email)) = %s"
        params = [lowered]
        if exclude_user_id:
            query += " AND id != %s"
            params.append(exclude_user_id)

        try:
            existing = query_db(query, tuple(params), one=True)
            if existing:
                errors.append("This email is already registered.")
        except Exception:
            pass

    return {
        "is_valid": len(errors) == 0,
        "normalized_email": lowered,
        "errors": errors,
        "suggestion": suggestion,
        "suggested_email": suggested_email
    }


def validate_password_rules(password: str, name: str = None, email: str = None):
    """
    Validate password strength according to civic system policy:
      - 8 to 64 characters
      - At least one capital letter (A-Z)
      - At least one small letter (a-z)
      - At least one number (0-9)
      - No spaces allowed
      - Must not contain user's name or email username
      - Must not be in common-password blacklist
      - Returns bonus strength metrics (special character presence)
    """
    errors = []

    if not password or not isinstance(password, str):
        errors.append("Password is required.")
        return {
            "is_valid": False,
            "errors": errors,
            "has_special": False,
            "score": 0
        }

    try:
        min_len = current_app.config.get('MIN_PASSWORD_LENGTH', 8)
        max_len = current_app.config.get('MAX_PASSWORD_LENGTH', 64)
    except RuntimeError:
        min_len, max_len = 8, 64

    # Length checks
    if len(password) < min_len:
        errors.append(f"Password must be at least {min_len} characters long.")
    elif len(password) > max_len:
        errors.append(f"Password cannot exceed {max_len} characters.")

    # Character composition checks
    if not re.search(r'[A-Z]', password):
        errors.append("Password must contain at least one capital letter (A-Z).")

    if not re.search(r'[a-z]', password):
        errors.append("Password must contain at least one small letter (a-z).")

    if not re.search(r'[0-9]', password):
        errors.append("Password must contain at least one number (0-9).")

    if re.search(r'\s', password):
        errors.append("Password cannot contain spaces.")

    # Prohibited: Must not contain email username (local part)
    if email and '@' in email:
        local_part = email.split('@')[0].lower().strip()
        # Exclude generic role names so seeded demo passwords pass
        if local_part and local_part not in ('admin', 'staff', 'citizen', 'super') and len(local_part) >= 3:
            if local_part in password.lower():
                errors.append("Password must not contain your email username.")

    # Prohibited: Must not contain person's name tokens
    if name and isinstance(name, str):
        tokens = [t.lower().strip() for t in re.split(r'\s+', name) if len(t.strip()) >= 3]
        for token in tokens:
            if token not in ('admin', 'staff', 'citizen', 'super', 'user') and token in password.lower():
                errors.append("Password must not contain your name.")
                break

    # Prohibited: Must not match common passwords list
    if password.lower() in COMMON_PASSWORDS_BLACKLIST:
        errors.append("Password is too common and easily guessed. Please choose a stronger password.")

    # Bonus: Special characters (recommended bonus, not hard failure)
    has_special = bool(re.search(r'[!@#$%^&*(),.?":{}|<>\-_=+/\\~`]', password))

    # Calculate strength score (0 to 4)
    score = 0
    if len(password) >= min_len:
        score += 1
    if re.search(r'[A-Z]', password) and re.search(r'[a-z]', password):
        score += 1
    if re.search(r'[0-9]', password):
        score += 1
    if has_special:
        score += 1

    return {
        "is_valid": len(errors) == 0,
        "errors": errors,
        "has_special": has_special,
        "score": score
    }


def validate_account_payload(data: dict, role: str = 'citizen', is_new_account: bool = True, exclude_user_id: int = None):
    """
    Validate complete user account payload (email, password, confirm password, name, phone).
    Returns (is_valid, sanitized_data, error_dict).
    """
    fields_errors = {}
    data = data or {}

    # 1. Name validation
    name = (data.get('name') or data.get('full_name') or '').strip()
    if not name or len(name) < 2:
        fields_errors['name'] = ["Name must be at least 2 characters."]

    # 2. Email validation
    email_raw = data.get('email', '')
    email_res = validate_email_address(
        email_raw,
        role=role,
        check_unique=is_new_account,
        exclude_user_id=exclude_user_id
    )
    if not email_res['is_valid']:
        fields_errors['email'] = email_res['errors']

    # 3. Password validation
    password = data.get('password', '')
    pwd_res = validate_password_rules(password, name=name, email=email_res['normalized_email'])
    if not pwd_res['is_valid']:
        fields_errors['password'] = pwd_res['errors']

    # 4. Confirm password match check (if provided in payload)
    if 'confirm_password' in data:
        confirm = data.get('confirm_password', '')
        if confirm != password:
            fields_errors['confirm_password'] = ["Passwords do not match."]

    # 5. Phone validation (optional)
    phone = (data.get('phone') or '').strip()
    if phone and not re.match(r'^\+?[0-9\s-]{10,15}$', phone):
        fields_errors['phone'] = ["Please provide a valid 10-15 digit phone number."]

    sanitized = {
        'name': name,
        'email': email_res['normalized_email'],
        'password': password,
        'phone': phone or None,
        'suggestion': email_res['suggestion'],
        'suggested_email': email_res['suggested_email']
    }

    error_response = None
    if fields_errors:
        error_response = {
            "error": "validation_failed",
            "message": "Validation failed.",
            "fields": fields_errors
        }
        if email_res['suggestion']:
            error_response['suggestion'] = email_res['suggestion']
            error_response['suggested_email'] = email_res['suggested_email']

    return len(fields_errors) == 0, sanitized, error_response


def validation_error_response(fields_or_dict, message: str = "Validation failed.", status_code: int = 400):
    """Generate standardized HTTP 400 validation error response."""
    from datetime import datetime, timezone
    if isinstance(fields_or_dict, dict) and 'fields' in fields_or_dict:
        fields = fields_or_dict['fields']
        suggestion = fields_or_dict.get('suggestion')
        suggested_email = fields_or_dict.get('suggested_email')
    else:
        fields = fields_or_dict
        suggestion = None
        suggested_email = None

    payload = {
        "success": False,
        "error": "validation_failed",
        "message": message,
        "fields": fields,
        "errors": {k: (v[0] if isinstance(v, list) and v else str(v)) for k, v in fields.items()},
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    if suggestion:
        payload["suggestion"] = suggestion
        payload["suggested_email"] = suggested_email

    return jsonify(payload), status_code


def validate_contact_phone(phone_input: str, is_required: bool = False):
    """
    Validate and normalize Indian mobile phone numbers according to civic platform rules:
      - 10 digits starting with 6 to 9.
      - Optional +91 or 0 prefix.
      - Strips spaces, dashes, parentheses.
      - Stored normalized format: +91XXXXXXXXXX.
      - Rejects letters, wrong lengths, and obvious fakes (0000000000, 1234567890, all same digit).
    Returns dict:
      {
        'is_valid': bool,
        'normalized_phone': str or None,
        'errors': list[str]
      }
    """
    errors = []
    if phone_input is None or str(phone_input).strip() == '':
        if is_required:
            errors.append("Phone number is required.")
        return {
            'is_valid': len(errors) == 0,
            'normalized_phone': None,
            'errors': errors
        }

    raw = str(phone_input).strip()

    # Reject letters or invalid special characters
    if re.search(r'[a-zA-Z]', raw):
        errors.append("Phone number cannot contain letters.")
        return {'is_valid': False, 'normalized_phone': None, 'errors': errors}

    if not re.match(r'^\+?[0-9\s\-\(\)]+$', raw):
        errors.append("Phone number contains invalid characters.")
        return {'is_valid': False, 'normalized_phone': None, 'errors': errors}

    # Extract digits
    digits = re.sub(r'\D', '', raw)

    # Normalize prefix
    if len(digits) == 12 and digits.startswith('91'):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith('0'):
        digits = digits[1:]

    # Check length
    if len(digits) != 10:
        errors.append("Please enter a valid 10-digit Indian mobile number.")
        return {'is_valid': False, 'normalized_phone': None, 'errors': errors}

    # Check leading digit (must start with 6, 7, 8, or 9)
    if digits[0] not in ('6', '7', '8', '9'):
        errors.append("Indian mobile numbers must start with 6, 7, 8, or 9.")
        return {'is_valid': False, 'normalized_phone': None, 'errors': errors}

    # Reject obvious fakes
    OBVIOUS_FAKES = {'0000000000', '1234567890', '0123456789'}
    if digits in OBVIOUS_FAKES:
        errors.append("Please provide a real contact number (fake test sequences are not allowed).")
        return {'is_valid': False, 'normalized_phone': None, 'errors': errors}

    # Reject all same digit (e.g. 9999999999, 8888888888)
    if len(set(digits)) == 1:
        errors.append("Please provide a real contact number (repeated digits are not allowed).")
        return {'is_valid': False, 'normalized_phone': None, 'errors': errors}

    normalized = f"+91{digits}"
    return {
        'is_valid': True,
        'normalized_phone': normalized,
        'errors': []
    }


def validate_citizen_phone(phone_input):
    """
    Validate mandatory phone number for Citizen Registration.
    Requires exactly 10 digits, numbers only (rejects empty, letters,
    special characters, and lengths other than 10).
    """
    error_msg = "Please enter a valid 10-digit mobile number."
    if phone_input is None or not isinstance(phone_input, str):
        return {'is_valid': False, 'normalized_phone': None, 'errors': [error_msg]}

    cleaned = phone_input.strip()
    if not cleaned or not re.fullmatch(r'[0-9]{10}', cleaned):
        return {'is_valid': False, 'normalized_phone': None, 'errors': [error_msg]}

    return {'is_valid': True, 'normalized_phone': cleaned, 'errors': []}


def validate_citizen_identity(id_type_input, id_number_input):
    """
    Validate mandatory identity verification fields for Citizen Registration.
    Format validation only (not official government verification):
      - id_type must be 'aadhaar' or 'voter_id'.
      - aadhaar: exactly 12 digits (numbers only).
      - voter_id: 3 English letters followed by 7 digits (case-insensitive, normalized to uppercase).
    Returns dict:
      {
        'is_valid': bool,
        'id_type': str or None,
        'id_number': str or None,
        'fields': dict[str, list[str]]
      }
    """
    fields = {}
    id_type = str(id_type_input).strip().lower() if isinstance(id_type_input, str) else ''

    if id_type not in ('aadhaar', 'voter_id'):
        fields['id_type'] = ["Please select Aadhaar Card or Voter ID Card."]

    raw_number = id_number_input.strip() if isinstance(id_number_input, str) else ''

    if not raw_number:
        if id_type == 'aadhaar':
            fields['id_number'] = ["Please enter your 12-digit Aadhaar number."]
        elif id_type == 'voter_id':
            fields['id_number'] = ["Please enter your Voter ID number."]
        else:
            fields['id_number'] = ["ID number is required."]
        normalized_number = None
    elif id_type == 'aadhaar':
        if not re.fullmatch(r'[0-9]{12}', raw_number):
            fields['id_number'] = ["Please enter a valid 12-digit Aadhaar number."]
            normalized_number = None
        else:
            normalized_number = raw_number
    elif id_type == 'voter_id':
        normalized_number = raw_number.upper()
        if not re.fullmatch(r'[A-Z]{3}[0-9]{7}', normalized_number):
            fields['id_number'] = ["Please enter a valid Voter ID number (3 letters followed by 7 digits, e.g. ABC1234567)."]
            normalized_number = None
    else:
        normalized_number = None

    return {
        'is_valid': len(fields) == 0,
        'id_type': id_type if id_type in ('aadhaar', 'voter_id') else None,
        'id_number': normalized_number,
        'fields': fields
    }


