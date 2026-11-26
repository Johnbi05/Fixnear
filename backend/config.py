import os
from datetime import timedelta
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
# Load .env file from backend directory if present
load_dotenv(os.path.join(BASE_DIR, '.env'))

class Config:
    """Base application configuration."""
    SECRET_KEY = os.environ.get('SECRET_KEY', 'fixnear-super-secret-key-change-in-production-2026')
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'fixnear-jwt-secret-key-final-year-project-btech')
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=int(os.environ.get('JWT_EXPIRY_HOURS', '24')))
    JWT_BLACKLIST_ENABLED = True
    JWT_BLACKLIST_TOKEN_CHECKS = ['access']
    
    # Database Settings
    DATABASE_TYPE = os.environ.get('DATABASE_TYPE', 'mysql').lower() # 'mysql' or 'sqlite'
    MYSQL_HOST = os.environ.get('MYSQL_HOST', '127.0.0.1')
    MYSQL_PORT = int(os.environ.get('MYSQL_PORT', '3306'))
    MYSQL_USER = os.environ.get('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', '')
    MYSQL_DB = os.environ.get('MYSQL_DB', 'fixnear_db')
    
    # Absolute path for SQLite fallback/standalone mode
    default_sqlite = os.path.abspath(os.path.join(BASE_DIR, '..', 'database', 'fixnear.db'))
    SQLITE_PATH = os.environ.get('SQLITE_PATH')
    if not SQLITE_PATH or not os.path.isabs(SQLITE_PATH):
        SQLITE_PATH = default_sqlite
    
    # Upload Settings
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads')
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 Megabytes
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}
    
    # Duplicate Detection Tuning
    DUPLICATE_WINDOW_DAYS = int(os.environ.get('DUPLICATE_WINDOW_DAYS', '30'))
    DUPLICATE_SIMILARITY_THRESHOLD = float(os.environ.get('DUPLICATE_SIMILARITY_THRESHOLD', '0.55'))
    
    # Registration Limits & Security Codes
    MAX_CITIZENS = int(os.environ.get('MAX_CITIZENS', '20'))
    MAX_STAFF = int(os.environ.get('MAX_STAFF', '10'))
    MAX_PENDING_STAFF = int(os.environ.get('MAX_PENDING_STAFF', '10'))
    MAX_ADMINS = int(os.environ.get('MAX_ADMINS', '2'))
    ADMIN_SETUP_CODE = os.environ.get('ADMIN_SETUP_CODE', 'FIXNEAR-ADMIN-2026-SETUP')

    # Email & Password Validation Rules
    BLOCK_DISPOSABLE_EMAILS = os.environ.get('BLOCK_DISPOSABLE_EMAILS', 'false').lower() == 'true'
    staff_domains_raw = os.environ.get('STAFF_EMAIL_DOMAINS', '')
    STAFF_EMAIL_DOMAINS = [d.strip().lower() for d in staff_domains_raw.split(',') if d.strip()] if staff_domains_raw else []
    MIN_PASSWORD_LENGTH = int(os.environ.get('MIN_PASSWORD_LENGTH', '8'))
    MAX_PASSWORD_LENGTH = int(os.environ.get('MAX_PASSWORD_LENGTH', '64'))

    # CORS Origin
    CORS_ORIGINS = os.environ.get('CORS_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000').split(',')

class TestConfig(Config):
    """Testing configuration with isolated file-backed test SQLite database."""
    TESTING = True
    DATABASE_TYPE = 'sqlite'
    SQLITE_PATH = os.path.abspath(os.path.join(BASE_DIR, '..', 'database', 'test_fixnear.db'))
    WTF_CSRF_ENABLED = False
    MAX_CITIZENS = 3
    MAX_STAFF = 5
    MAX_PENDING_STAFF = 10
    MAX_ADMINS = 1
    ADMIN_SETUP_CODE = 'TEST-ADMIN-SETUP-CODE-2026'
    STAFF_EMAIL_DOMAINS = []

