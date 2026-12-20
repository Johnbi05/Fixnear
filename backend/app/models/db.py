import os
import sqlite3
import pymysql
import pymysql.cursors
from flask import current_app, g

_mysql_unreachable = False
_mysql_schema_checked = False


def _ensure_mysql_identity_columns(conn):
    """Non-destructively ensure citizen identity columns exist on MySQL users table."""
    global _mysql_schema_checked
    if _mysql_schema_checked:
        return
    try:
        with conn.cursor() as cur:
            for col_name, col_def in (
                ('id_type', 'VARCHAR(20) DEFAULT NULL'),
                ('id_number_hash', 'VARCHAR(255) DEFAULT NULL'),
                ('id_last4', 'VARCHAR(4) DEFAULT NULL'),
            ):
                cur.execute(
                    """
                    SELECT COUNT(*) AS cnt FROM information_schema.COLUMNS
                    WHERE TABLE_SCHEMA = DATABASE()
                      AND TABLE_NAME = 'users'
                      AND COLUMN_NAME = %s
                    """,
                    (col_name,),
                )
                row = cur.fetchone()
                if row and row.get('cnt', 0) == 0:
                    cur.execute(f"ALTER TABLE `users` ADD COLUMN `{col_name}` {col_def}")
        conn.commit()
        _mysql_schema_checked = True
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass

def get_db():
    """Retrieve or create the database connection for the current application context."""
    global _mysql_unreachable
    if 'db' not in g:
        config = current_app.config
        db_type = config.get('DATABASE_TYPE', 'mysql').lower()

        if db_type == 'mysql' and not _mysql_unreachable:
            try:
                g.db = pymysql.connect(
                    host=config.get('MYSQL_HOST', '127.0.0.1'),
                    port=int(config.get('MYSQL_PORT', 3306)),
                    user=config.get('MYSQL_USER', 'root'),
                    password=config.get('MYSQL_PASSWORD', ''),
                    database=config.get('MYSQL_DB', 'fixnear_db'),
                    charset='utf8mb4',
                    cursorclass=pymysql.cursors.DictCursor,
                    autocommit=False,
                    connect_timeout=0.2
                )
                g.db_type = 'mysql'
                _ensure_mysql_identity_columns(g.db)
            except Exception as e:
                _mysql_unreachable = True
                current_app.logger.warning(f"Could not connect to MySQL server ({e}). Falling back to SQLite.")
                sqlite_path = config.get('SQLITE_PATH', ':memory:')
                if sqlite_path != ':memory:':
                    os.makedirs(os.path.dirname(os.path.abspath(sqlite_path)), exist_ok=True)
                g.db = sqlite3.connect(sqlite_path)
                g.db.row_factory = sqlite3.Row
                g.db_type = 'sqlite'
                init_sqlite_schema(g.db)
        else:
            sqlite_path = config.get('SQLITE_PATH', ':memory:')
            if sqlite_path != ':memory:':
                os.makedirs(os.path.dirname(os.path.abspath(sqlite_path)), exist_ok=True)
            g.db = sqlite3.connect(sqlite_path)
            g.db.row_factory = sqlite3.Row
            g.db_type = 'sqlite'
            init_sqlite_schema(g.db)

    return g.db

def close_db(e=None):
    """Close the database connection at the end of the request."""
    db = g.pop('db', None)
    if db is not None:
        try:
            db.close()
        except Exception:
            pass

def query_db(query, args=(), one=False):
    """Execute a SELECT query and return dictionary row(s)."""
    db = get_db()
    db_type = getattr(g, 'db_type', 'mysql')

    if db_type == 'sqlite':
        query = query.replace('%s', '?').replace('NOW()', 'CURRENT_TIMESTAMP').replace('now()', 'CURRENT_TIMESTAMP')
        cur = db.cursor()
        cur.execute(query, args)
        rv = cur.fetchall()
        cur.close()
        if rv:
            rows = [dict(row) for row in rv]
            return rows[0] if one else rows
        return None if one else []
    else:
        with db.cursor() as cur:
            cur.execute(query, args)
            rv = cur.fetchall()
            if rv:
                return rv[0] if one else rv
            return None if one else []

def execute_db(query, args=(), commit=True):
    """Execute an INSERT, UPDATE, or DELETE query. Returns lastrowid or rowcount."""
    db = get_db()
    db_type = getattr(g, 'db_type', 'mysql')

    if db_type == 'sqlite':
        query = query.replace('%s', '?').replace('NOW()', 'CURRENT_TIMESTAMP').replace('now()', 'CURRENT_TIMESTAMP')
        cur = db.cursor()
        cur.execute(query, args)
        if commit:
            db.commit()
        last_id = cur.lastrowid
        row_count = cur.rowcount
        cur.close()
        return {'lastrowid': last_id, 'rowcount': row_count}
    else:
        with db.cursor() as cur:
            cur.execute(query, args)
            if commit:
                db.commit()
            return {'lastrowid': cur.lastrowid, 'rowcount': cur.rowcount}

def init_sqlite_schema(conn):
    """Initialize SQLite tables matching the MySQL schema for local test/fallback compatibility."""
    cur = conn.cursor()
    cur.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        phone TEXT,
        role TEXT NOT NULL DEFAULT 'citizen',
        approval_status TEXT NOT NULL DEFAULT 'approved',
        department TEXT,
        id_type TEXT,
        id_number_hash TEXT,
        id_last4 TEXT,
        is_active INTEGER NOT NULL DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        description TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS complaints (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        complaint_code TEXT NOT NULL UNIQUE,
        user_id INTEGER NOT NULL,
        category_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        description TEXT NOT NULL,
        location_text TEXT NOT NULL,
        contact_phone TEXT,
        call_consent INTEGER NOT NULL DEFAULT 0,
        landmark TEXT,
        latitude REAL,
        longitude REAL,
        image_path TEXT,
        priority TEXT NOT NULL DEFAULT 'medium',
        status TEXT NOT NULL DEFAULT 'Reported',
        assigned_staff_id INTEGER,
        resolution_notes TEXT,
        duplicate_of INTEGER,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (id),
        FOREIGN KEY (category_id) REFERENCES categories (id),
        FOREIGN KEY (assigned_staff_id) REFERENCES users (id),
        FOREIGN KEY (duplicate_of) REFERENCES complaints (id)
    );

    CREATE TABLE IF NOT EXISTS complaint_status_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        complaint_id INTEGER NOT NULL,
        old_status TEXT,
        new_status TEXT NOT NULL,
        changed_by INTEGER NOT NULL,
        remarks TEXT,
        changed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (complaint_id) REFERENCES complaints (id),
        FOREIGN KEY (changed_by) REFERENCES users (id)
    );

    CREATE TABLE IF NOT EXISTS notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        complaint_id INTEGER,
        message TEXT NOT NULL,
        event_key TEXT UNIQUE,
        is_read INTEGER NOT NULL DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users (id),
        FOREIGN KEY (complaint_id) REFERENCES complaints (id)
    );

    CREATE TABLE IF NOT EXISTS revoked_tokens (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        jti TEXT NOT NULL UNIQUE,
        revoked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        expires_at TIMESTAMP NOT NULL
    );
    """)

    # Check and add missing columns to users if created by earlier schema
    try:
        cur.execute("ALTER TABLE users ADD COLUMN approval_status TEXT NOT NULL DEFAULT 'approved'")
    except Exception:
        pass

    try:
        cur.execute("ALTER TABLE users ADD COLUMN department TEXT")
    except Exception:
        pass

    try:
        cur.execute("ALTER TABLE users ADD COLUMN id_type TEXT")
    except Exception:
        pass

    try:
        cur.execute("ALTER TABLE users ADD COLUMN id_number_hash TEXT")
    except Exception:
        pass

    try:
        cur.execute("ALTER TABLE users ADD COLUMN id_last4 TEXT")
    except Exception:
        pass

    try:
        cur.execute("ALTER TABLE notifications ADD COLUMN event_key TEXT")
    except Exception:
        pass

    try:
        cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_notifications_event_key ON notifications (event_key)")
    except Exception:
        pass

    try:
        cur.execute("UPDATE users SET email = LOWER(TRIM(email)) WHERE email IS NOT NULL AND email != LOWER(TRIM(email))")
        cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_users_email_lower ON users (email)")
    except Exception:
        pass

    try:
        cur.execute("ALTER TABLE complaints ADD COLUMN contact_phone TEXT")
    except Exception:
        pass

    try:
        cur.execute("ALTER TABLE complaints ADD COLUMN call_consent INTEGER NOT NULL DEFAULT 0")
    except Exception:
        pass

    try:
        cur.execute("ALTER TABLE complaints ADD COLUMN landmark TEXT")
    except Exception:
        pass

    # Seed initial categories if none exist
    cur.execute("SELECT COUNT(*) FROM categories")
    if cur.fetchone()[0] == 0:
        default_cats = [
            ('Roads', 'Potholes, broken roads, damaged pavements, and road obstruction issues'),
            ('Streetlights', 'Non-functional streetlights, broken poles, and exposed wiring hazards'),
            ('Garbage', 'Overflowing community bins, uncollected waste, and illegal debris dumping'),
            ('Water Leakage', 'Main pipeline bursts, drinking water leakages, and broken public taps'),
            ('Drainage', 'Clogged storm drains, sewage overflow on road, and broken manhole covers'),
            ('Public Facilities', 'Damaged public park benches, broken bus shelters, and vandalized signs')
        ]
        cur.executemany("INSERT INTO categories (name, description) VALUES (?, ?)", default_cats)

    conn.commit()
    cur.close()
