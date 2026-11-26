import os
import uuid
import bcrypt
from werkzeug.utils import secure_filename
from flask import current_app

def hash_password(password: str) -> str:
    """Securely hash a plain password using bcrypt with salt rounds."""
    if isinstance(password, str):
        password_bytes = password.encode('utf-8')
    else:
        password_bytes = password
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password_bytes, salt).decode('utf-8')

def verify_password(stored_hash: str, password: str) -> bool:
    """Verify password against stored bcrypt hash, with backward-compatibility fallback."""
    if not stored_hash or not password:
        return False
    try:
        if isinstance(password, str):
            password_bytes = password.encode('utf-8')
        else:
            password_bytes = password

        if isinstance(stored_hash, str):
            hash_bytes = stored_hash.encode('utf-8')
        else:
            hash_bytes = stored_hash

        if stored_hash.startswith(('$2b$', '$2a$', '$2y$')):
            return bcrypt.checkpw(password_bytes, hash_bytes)

        # Fallback in case a hash was created with werkzeug pbkdf2
        from werkzeug.security import check_password_hash
        return check_password_hash(stored_hash, password)
    except Exception:
        return False

def is_allowed_file(filename: str) -> bool:
    """Validate file extension against allowed image types."""
    if not filename or '.' not in filename:
        return False
    ext = filename.rsplit('.', 1)[1].lower()
    return ext in current_app.config.get('ALLOWED_EXTENSIONS', {'png', 'jpg', 'jpeg', 'webp'})

def save_uploaded_file(file_storage, subfolder: str = '') -> str:
    """
    Save an uploaded file safely:
    - Generates a UUID-based collision-resistant filename
    - Verifies extension
    - Prevents directory traversal attacks
    Returns relative filename path for database storage.
    """
    if not file_storage or file_storage.filename == '':
        return None

    filename = secure_filename(file_storage.filename)
    if not is_allowed_file(filename):
        raise ValueError("Invalid file format. Allowed formats: PNG, JPG, JPEG, WEBP.")

    ext = filename.rsplit('.', 1)[1].lower()
    unique_name = f"{uuid.uuid4().hex}.{ext}"

    upload_folder = current_app.config.get('UPLOAD_FOLDER')
    if subfolder:
        upload_folder = os.path.join(upload_folder, subfolder)
    os.makedirs(upload_folder, exist_ok=True)

    dest_path = os.path.join(upload_folder, unique_name)
    file_storage.save(dest_path)

    # Return relative path for URL and database references
    if subfolder:
        return f"{subfolder}/{unique_name}".replace('\\', '/')
    return unique_name
