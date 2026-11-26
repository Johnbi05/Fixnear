"""
FixNear - Database Seeder Script (Idempotent)
Populates civic categories, demo user accounts (Admin, 3 Staff, Citizens),
20 realistic complaints across all workflow states, history, and notifications.
Compatible with both MySQL and SQLite databases.
"""

import os
import sys
from datetime import datetime, timedelta

# Add backend directory to sys.path
BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'backend'))
sys.path.insert(0, BACKEND_DIR)

from app import create_app
from app.models.db import get_db, execute_db, query_db
from app.utils.security import hash_password

app = create_app()

def seed_database():
    with app.app_context():
        print("=====================================================================")
        print(" [*] Seeding FixNear Database (Idempotent)")
        print("=====================================================================")
        db = get_db()

        # 1. Clear existing transactional data in reverse dependency order
        print(" -> Clearing existing complaints, history, and notifications...")
        tables = ['revoked_tokens', 'notifications', 'complaint_status_history', 'complaints']
        for tbl in tables:
            try:
                execute_db(f"DELETE FROM {tbl}")
            except Exception as e:
                print(f"    Note on {tbl}: {e}")

        # 2. Seed Categories (Idempotent)
        print(" -> Seeding civic problem categories...")
        categories_data = [
            ("Roads", "Potholes, broken roads, damaged pavements, and road obstruction issues"),
            ("Streetlights", "Non-functional streetlights, broken poles, and exposed wiring hazards"),
            ("Garbage", "Overflowing community bins, uncollected waste, and illegal debris dumping"),
            ("Water Leakage", "Main pipeline bursts, drinking water leakages, and broken public taps"),
            ("Drainage", "Clogged storm drains, sewage overflow on road, and broken manhole covers"),
            ("Public Facilities", "Damaged public park benches, broken bus shelters, and vandalized signs")
        ]

        cat_ids = {}
        for name, desc in categories_data:
            existing_cat = query_db("SELECT id FROM categories WHERE name = %s", (name,), one=True)
            if existing_cat:
                cat_ids[name] = existing_cat['id']
                execute_db("UPDATE categories SET description = %s WHERE id = %s", (desc, existing_cat['id']))
            else:
                res = execute_db(
                    "INSERT INTO categories (name, description, created_at) VALUES (%s, %s, NOW())",
                    (name, desc)
                )
                cat_ids[name] = res['lastrowid']

        # 3. Seed Users (Idempotent: Admin, 3 Staff, 3 Citizens)
        print(" -> Provisioning demo user accounts (Admin, 3 Staff, Citizens)...")
        users_data = [
            # Admins
            ("Super Admin", "admin@fixnear.gov.in", "Admin@123", "+91 98765 43210", "admin", "Administration"),
            # Staff (3 dedicated field staff technicians)
            ("Vikram Verma", "vikram.roads@fixnear.gov.in", "Staff@123", "+91 98765 43211", "staff", "Roads & Streetlights"),
            ("Rajesh Sharma", "rajesh.sharma@fixnear.gov.in", "Staff@123", "+91 98765 43212", "staff", "Water & Drainage"),
            ("Priya Patel", "priya.patel@fixnear.gov.in", "Staff@123", "+91 98765 43213", "staff", "Sanitation & Garbage"),
            # Citizens
            ("Amit Kumar", "amit.kumar@gmail.com", "Citizen@123", "+91 98765 43214", "citizen", None),
            ("Sneha Reddy", "sneha.reddy@gmail.com", "Citizen@123", "+91 98765 43215", "citizen", None),
            ("Vikram Malhotra", "vikram.m@gmail.com", "Citizen@123", "+91 98765 43216", "citizen", None)
        ]

        user_ids = {}
        for name, email, pwd, phone, role, dept in users_data:
            email_clean = email.strip().lower()
            hashed = hash_password(pwd)
            existing_user = query_db("SELECT id FROM users WHERE LOWER(TRIM(email)) = %s", (email_clean,), one=True)
            if existing_user:
                execute_db(
                    """
                    UPDATE users
                    SET name = %s, password_hash = %s, phone = %s, role = %s,
                        approval_status = 'approved', department = %s, is_active = 1
                    WHERE id = %s
                    """,
                    (name, hashed, phone, role, dept, existing_user['id'])
                )
                user_ids[email_clean] = existing_user['id']
            else:
                res = execute_db(
                    """
                    INSERT INTO users (name, email, password_hash, phone, role, approval_status, department, is_active, created_at)
                    VALUES (%s, %s, %s, %s, %s, 'approved', %s, 1, NOW())
                    """,
                    (name, email_clean, hashed, phone, role, dept)
                )
                user_ids[email_clean] = res['lastrowid']

        admin_id = user_ids["admin@fixnear.gov.in"]
        staff_vikram = user_ids["vikram.roads@fixnear.gov.in"]
        staff_rajesh = user_ids["rajesh.sharma@fixnear.gov.in"]
        staff_priya = user_ids["priya.patel@fixnear.gov.in"]
        cit_amit = user_ids["amit.kumar@gmail.com"]
        cit_sneha = user_ids["sneha.reddy@gmail.com"]
        cit_vikram = user_ids["vikram.m@gmail.com"]

        # 4. Seed 20 Realistic Complaints across various workflow states
        print(" -> Seeding 20 realistic complaints across all workflow states...")
        complaints_data = [
            (
                "FN-2026-00001", cit_amit, cat_ids["Roads"],
                "Dangerous pothole near MG Road Metro Pillar 142",
                "A massive pothole has opened up right after recent rains. Multiple two-wheelers have skidded.",
                "MG Road near Pillar 142, Ward 12, Bengaluru",
                12.971598, 77.594562, "high", "Closed", staff_vikram,
                "Pothole asphalt filling completed, compacted with roller, inspected and verified.",
                None, 8, 4
            ),
            (
                "FN-2026-00002", cit_sneha, cat_ids["Streetlights"],
                "Continuous flickering streetlights in 4th Cross Indiranagar",
                "Three consecutive LED streetlights have been flickering constantly for the past 4 days.",
                "4th Cross, 12th Main, Indiranagar, Bengaluru",
                12.978369, 77.640835, "medium", "Resolved", staff_priya,
                "Replaced faulty capacitor and LED driver unit on all three lamp posts.",
                None, 6, 2
            ),
            (
                "FN-2026-00003", cit_vikram, cat_ids["Garbage"],
                "Massive uncollected garbage mound outside Community Hall",
                "Garbage collection truck has skipped this point for 3 consecutive days. Stray dogs scattering waste.",
                "Near Ward 45 Community Hall, Jayanagar 4th Block",
                12.929869, 77.582425, "high", "In Progress", staff_rajesh,
                "Sanitation truck dispatched with team. Primary lifting underway.",
                None, 3, None
            ),
            (
                "FN-2026-00004", cit_amit, cat_ids["Water Leakage"],
                "Major drinking water pipe burst flooding residential lane",
                "Clean drinking water is gushing out under high pressure from beneath the paved footpath.",
                "Opposite House #42, Koramangala 5th Block",
                12.935242, 77.624462, "urgent", "Assigned", staff_priya,
                None, None, 1, None
            ),
            (
                "FN-2026-00005", cit_sneha, cat_ids["Drainage"],
                "Open and damaged sewage manhole cover on walking path",
                "Concrete lid has shattered into pieces leaving a 3-foot deep drop open to pedestrians.",
                "Service Road, Outer Ring Road, Bellandur",
                12.926031, 77.676246, "urgent", "Verified", None,
                None, None, 1, None
            ),
            (
                "FN-2026-00006", cit_vikram, cat_ids["Public Facilities"],
                "Vandalized children swing set in Shanti Park",
                "Two iron chains of the children swing are snapped and hanging loose with sharp edges exposed.",
                "Shanti Park, BTM Layout 2nd Stage",
                12.916576, 77.610116, "medium", "Reported", None,
                None, None, 0, None
            ),
            (
                "FN-2026-00007", cit_amit, cat_ids["Roads"],
                "Demand for speed breaker inside gated apartment community",
                "Need speed hump installed inside our private apartment society compound.",
                "Green Meadows Apartments, Internal Driveway, Sarjapur Road",
                12.912340, 77.685410, "low", "Rejected", None,
                "Rejected: Municipal corporation is not authorized to execute road works inside private properties.",
                None, 10, None
            ),
            (
                "FN-2026-00008", cit_sneha, cat_ids["Roads"],
                "Cave-in of tar surface near drainage trench",
                "Recent telecom fiber digging left an unpaved patch that has sunk 8 inches below road grade.",
                "17th Main Road, HSR Layout Sector 3",
                12.911622, 77.638862, "high", "In Progress", staff_vikram,
                "Gravel base re-leveled. Bitumen paving scheduled for tonight.",
                None, 4, None
            ),
            (
                "FN-2026-00009", cit_vikram, cat_ids["Streetlights"],
                "Pole light knocked over by heavy transport vehicle",
                "A container truck struck streetlight pole #L-44. Pole is bent at a 45 degree angle.",
                "Hosur Road Service Lane, Electronic City Phase 1",
                12.845214, 77.660168, "urgent", "Assigned", staff_priya,
                None, None, 1, None
            ),
            (
                "FN-2026-00010", cit_amit, cat_ids["Garbage"],
                "Commercial fish market waste dumped at lake boundary",
                "Plastic crates and rotting fish entrails dumped near the lake jogging track.",
                "Agara Lake North Promenade, HSR Layout",
                12.923412, 77.648120, "high", "Closed", staff_rajesh,
                "Waste fully cleared by bulk sanitation squad. Notice served to nearby market vendors.",
                None, 14, 12
            ),
            (
                "FN-2026-00011", cit_sneha, cat_ids["Water Leakage"],
                "Leaking overhead municipal distribution valve",
                "Water valve dripping steadily at approximately 20 liters per hour since yesterday morning.",
                "Near Water Tank, Malleshwaram 8th Cross",
                13.003140, 77.570220, "medium", "Resolved", staff_priya,
                "Gasket replaced on 6-inch gate valve and pressure tested up to 4.5 bar with zero leaks.",
                None, 5, 2
            ),
            (
                "FN-2026-00012", cit_vikram, cat_ids["Drainage"],
                "Overflowing septic drainage spilling into stormwater drain",
                "Untreated blackwater backflow detected near primary school during morning hours.",
                "Cross 7, Rajajinagar 2nd Block",
                12.998420, 77.554100, "urgent", "In Progress", staff_rajesh,
                "Jetting machine deployed to clear silt blockage in downstream 600mm line.",
                None, 2, None
            ),
            (
                "FN-2026-00013", cit_amit, cat_ids["Public Facilities"],
                "Damaged bus shelter glass panel and roof sheets",
                "Strong winds shattered one glass side panel and loose aluminum roof sheets are clattering.",
                "Bustop opposite Forum Mall, Hosur Road, Koramangala",
                12.934890, 77.611230, "medium", "Verified", None,
                None, None, 1, None
            ),
            (
                "FN-2026-00014", cit_sneha, cat_ids["Roads"],
                "Deep road trench left unfilled after water pipeline repair",
                "Water board completed pipe laying 10 days ago but did not restore the road cut.",
                "10th Main, Vijayanagar, Bengaluru",
                12.968210, 77.535420, "medium", "Assigned", staff_vikram,
                None, None, 2, None
            ),
            (
                "FN-2026-00015", cit_vikram, cat_ids["Streetlights"],
                "Dark stretch near Girls Hostel due to burned out bulbs",
                "Five solar streetlight batteries died and the entire 200m stretch is pitch dark at night.",
                "Near Maharani College Hostel, Palace Road",
                12.981240, 77.589120, "high", "Closed", staff_priya,
                "All 5 solar batteries replaced under warranty and dusk-to-dawn sensors recalibrated.",
                None, 18, 15
            ),
            (
                "FN-2026-00016", cit_amit, cat_ids["Garbage"],
                "Piles of garbage dumped outside Jayanagar community hall",
                "Waste and food containers left rotting near community hall gate.",
                "Community Hall Gate, Jayanagar 4th Block",
                12.929910, 77.582380, "medium", "Reported", None,
                None, None, 0, None
            ),
            (
                "FN-2026-00017", cit_sneha, cat_ids["Water Leakage"],
                "Drinking water line contaminated by nearby sewer line",
                "Tap water smells foul and appears cloudy in ward 31 residential houses.",
                "Kaveri Layout, Mahadevapura",
                12.989210, 77.698420, "urgent", "In Progress", staff_priya,
                "Water supply temporarily isolated for sanitary inspection. Contamination source found.",
                None, 2, None
            ),
            (
                "FN-2026-00018", cit_vikram, cat_ids["Drainage"],
                "Plastic bags clogging storm water drainage grate",
                "Water logging up to 1 foot whenever moderate rain occurs due to choked drainage grates.",
                "CMH Road Junction, Indiranagar",
                12.978110, 77.639800, "medium", "Closed", staff_rajesh,
                "Grates lifted and 2 truckloads of plastic debris extracted. Water drainage flow restored.",
                None, 22, 19
            ),
            (
                "FN-2026-00019", cit_amit, cat_ids["Public Facilities"],
                "Non-functional public e-toilet near Bus Stand",
                "Automated coin validator jammed and water flush pump not running.",
                "Opposite Majestic Central Bus Stand, Subhash Nagar",
                12.977430, 77.571290, "low", "Assigned", staff_rajesh,
                None, None, 1, None
            ),
            (
                "FN-2026-00020", cit_sneha, cat_ids["Roads"],
                "Loose gravel on sharp curve causing two-wheeler skids",
                "Sub-contractor spilled half-inch stones across the turning without cleaning.",
                "Ring Road underpass curve, Hebbal",
                13.035820, 77.597020, "high", "In Progress", staff_vikram,
                "Sweeping and road vacuum unit deployed.",
                None, 1, None
            )
        ]

        now = datetime.now()
        cit_phone_map = {
            cit_amit: ("+919876543214", "Near Metro Pillar / Community Hall Gate"),
            cit_sneha: ("+919876543215", "Opposite 4th Cross Medical Store"),
            cit_vikram: ("+919876543216", "Behind Shanti Park Bus Stand"),
        }
        for c in complaints_data:
            (code, uid, cat_id, title, desc, loc, lat, lng, prio, status, staff_id, notes, dup_of, days_ago, res_days_ago) = c
            created_dt = (now - timedelta(days=days_ago)).strftime('%Y-%m-%d %H:%M:%S')
            updated_dt = (now - timedelta(days=res_days_ago if res_days_ago is not None else days_ago)).strftime('%Y-%m-%d %H:%M:%S')

            c_phone, c_landmark = cit_phone_map.get(uid, ("+919876543214", "Main Road Landmark"))
            c_consent = 0 if code == "FN-2026-00006" else 1

            res = execute_db(
                """
                INSERT INTO complaints (
                    complaint_code, user_id, category_id, title, description, location_text,
                    contact_phone, call_consent, landmark,
                    latitude, longitude, priority, status, assigned_staff_id, resolution_notes,
                    duplicate_of, created_at, updated_at
                ) VALUES (
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s,
                    %s, %s, %s, %s, %s, %s,
                    %s, %s, %s
                )
                """,
                (code, uid, cat_id, title, desc, loc, c_phone, c_consent, c_landmark, lat, lng, prio, status, staff_id, notes, dup_of, created_dt, updated_dt)
            )
            cid = res['lastrowid']

            # Insert Status History
            execute_db(
                "INSERT INTO complaint_status_history (complaint_id, old_status, new_status, changed_by, remarks, changed_at) VALUES (%s, NULL, 'Reported', %s, 'Logged by citizen', %s)",
                (cid, uid, created_dt)
            )
            if status in ('Verified', 'Assigned', 'In Progress', 'Resolved', 'Closed'):
                execute_db(
                    "INSERT INTO complaint_status_history (complaint_id, old_status, new_status, changed_by, remarks, changed_at) VALUES (%s, 'Reported', 'Verified', %s, 'Verified by Admin', %s)",
                    (cid, admin_id, created_dt)
                )
            if status in ('Assigned', 'In Progress', 'Resolved', 'Closed') and staff_id:
                execute_db(
                    "INSERT INTO complaint_status_history (complaint_id, old_status, new_status, changed_by, remarks, changed_at) VALUES (%s, 'Verified', 'Assigned', %s, 'Assigned to field staff', %s)",
                    (cid, admin_id, created_dt)
                )
            if status in ('In Progress', 'Resolved', 'Closed') and staff_id:
                execute_db(
                    "INSERT INTO complaint_status_history (complaint_id, old_status, new_status, changed_by, remarks, changed_at) VALUES (%s, 'Assigned', 'In Progress', %s, 'Repair work initiated', %s)",
                    (cid, staff_id, updated_dt)
                )
            if status in ('Resolved', 'Closed') and staff_id:
                execute_db(
                    "INSERT INTO complaint_status_history (complaint_id, old_status, new_status, changed_by, remarks, changed_at) VALUES (%s, 'In Progress', 'Resolved', %s, %s, %s)",
                    (cid, staff_id, notes or 'Resolved by staff', updated_dt)
                )
            if status == 'Closed':
                execute_db(
                    "INSERT INTO complaint_status_history (complaint_id, old_status, new_status, changed_by, remarks, changed_at) VALUES (%s, 'Resolved', 'Closed', %s, 'Verified and closed by admin', %s)",
                    (cid, admin_id, updated_dt)
                )
            if status == 'Rejected':
                execute_db(
                    "INSERT INTO complaint_status_history (complaint_id, old_status, new_status, changed_by, remarks, changed_at) VALUES (%s, 'Reported', 'Rejected', %s, %s, %s)",
                    (cid, admin_id, notes or 'Rejected', updated_dt)
                )

            # Insert Notifications (Idempotent by event_key)
            event_key = f"complaint:{cid}:{status}:{uid}"
            existing_notif = query_db("SELECT id FROM notifications WHERE event_key = %s", (event_key,), one=True)
            if not existing_notif:
                execute_db(
                    "INSERT INTO notifications (user_id, complaint_id, message, event_key, is_read, created_at) VALUES (%s, %s, %s, %s, 1, %s)",
                    (uid, cid, f"Complaint {code} ({title}) has status {status}.", event_key, created_dt)
                )

        print("\n=====================================================================")
        print(" [SUCCESS] FixNear Demo Accounts Ready (Documented Passwords)")
        print("=====================================================================")
        for user_entry in users_data:
            name, email, pwd, phone, role = user_entry[0], user_entry[1], user_entry[2], user_entry[3], user_entry[4]
            print(f" Role: {role:<8} | Email: {email:<30} | Password: {pwd}")
        print("=====================================================================\n")

if __name__ == '__main__':
    seed_database()

