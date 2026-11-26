"""
FixNear - Notifications Deduplication & Cleanup Script
Removes duplicate notification rows (same user, complaint, and message),
keeping the oldest row (lowest id), and backfills unique event keys.
Compatible with SQLite and MySQL.
"""

import os
import sys

# Add backend directory to sys.path
BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, BACKEND_DIR)

from app import create_app
from app.models.db import get_db, query_db, execute_db

def cleanup_duplicate_notifications():
    app = create_app()
    with app.app_context():
        print("=== FixNear Notification Cleanup & Deduplication ===")
        
        # 1. Ensure event_key column exists
        try:
            execute_db("ALTER TABLE notifications ADD COLUMN event_key VARCHAR(120)")
            print(" -> Added 'event_key' column to notifications table.")
        except Exception:
            # Column already exists
            pass

        # 2. Identify duplicate groups
        duplicates = query_db("""
            SELECT user_id, COALESCE(complaint_id, 0) AS cid, message,
                   COUNT(*) AS total_count, MIN(id) AS keep_id
            FROM notifications
            GROUP BY user_id, COALESCE(complaint_id, 0), message
            HAVING COUNT(*) > 1
        """)

        total_dups_removed = 0
        if duplicates:
            print(f" -> Found {len(duplicates)} duplicate notification groups:")
            for dup in duplicates:
                user_id = dup['user_id']
                cid = dup['cid']
                msg = dup['message']
                keep_id = dup['keep_id']
                count = dup['total_count']
                
                print(f"    - User {user_id}, Complaint {cid}: '{msg[:40]}...' ({count} copies, keeping ID {keep_id})")

                # Delete all rows except keep_id
                if cid == 0:
                    del_res = execute_db(
                        "DELETE FROM notifications WHERE user_id = %s AND complaint_id IS NULL AND message = %s AND id != %s",
                        (user_id, msg, keep_id)
                    )
                else:
                    del_res = execute_db(
                        "DELETE FROM notifications WHERE user_id = %s AND complaint_id = %s AND message = %s AND id != %s",
                        (user_id, cid, msg, keep_id)
                    )
                total_dups_removed += (count - 1)
        else:
            print(" -> No duplicate notification rows found.")

        # 3. Backfill missing event keys
        unkeyed = query_db("SELECT id, user_id, complaint_id FROM notifications WHERE event_key IS NULL")
        if unkeyed:
            print(f" -> Backfilling event_key for {len(unkeyed)} legacy notifications...")
            for row in unkeyed:
                legacy_key = f"legacy:{row['id']}"
                execute_db("UPDATE notifications SET event_key = %s WHERE id = %s", (legacy_key, row['id']))

        # 4. Enforce UNIQUE index on event_key
        try:
            execute_db("CREATE UNIQUE INDEX idx_notifications_event_key ON notifications (event_key)")
            print(" -> Created UNIQUE INDEX idx_notifications_event_key.")
        except Exception:
            pass

        total_remaining = query_db("SELECT COUNT(*) AS total FROM notifications", one=True)['total']
        print(f"\n[DONE] Successfully removed {total_dups_removed} duplicate notification(s).")
        print(f"       Total notifications remaining: {total_remaining}")
        print("====================================================")

if __name__ == '__main__':
    cleanup_duplicate_notifications()

