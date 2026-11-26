import requests
import json
import sys

BASE = 'http://127.0.0.1:5000/api'
results = []

def record(module, feature, status, details=''):
    results.append({
        'module': module,
        'feature': feature,
        'status': status,
        'details': details
    })
    tag = '[PASS]' if status == 'PASS' else '[FAIL]'
    print(f"{tag:<7} | {module:<10} | {feature:<32} | {details}")

print("=" * 80)
print("FixNear System Verification — Running All Functional Modules")
print("=" * 80)

# ==============================================================================
# 1. PUBLIC / GUEST MODULE
# ==============================================================================
try:
    r = requests.get(f'{BASE}/complaints/categories')
    if r.status_code == 200 and r.json().get('success'):
        cats = r.json().get('data', [])
        record('Public', 'Get Categories', 'PASS', f'{len(cats)} categories available')
    else:
        record('Public', 'Get Categories', 'FAIL', r.text[:80])
except Exception as e:
    record('Public', 'Get Categories', 'FAIL', str(e))

# Public Tracking by Complaint Code
try:
    r = requests.get(f'{BASE}/complaints/track/FN-2026-00001')
    if r.status_code == 200 and r.json().get('success'):
        code = r.json()['data']['complaint_code']
        st = r.json()['data']['status']
        record('Public', 'Track Complaint by Code', 'PASS', f'Found {code} with status: {st}')
    else:
        record('Public', 'Track Complaint by Code', 'FAIL', r.text[:80])
except Exception as e:
    record('Public', 'Track Complaint by Code', 'FAIL', str(e))

# ==============================================================================
# 2. CITIZEN MODULE
# ==============================================================================
citizen_token = None
try:
    r = requests.post(f'{BASE}/auth/login', json={
        'email': 'rahul.sharma@example.com',
        'password': 'CitizenPassword123!',
        'role': 'citizen'
    })
    if r.status_code == 200 and r.json().get('data', {}).get('token'):
        citizen_token = r.json()['data']['token']
        name = r.json()['data']['user']['name']
        record('Citizen', 'Citizen Login (JWT)', 'PASS', f'Logged in as {name}')
    else:
        record('Citizen', 'Citizen Login (JWT)', 'FAIL', r.text[:80])
except Exception as e:
    record('Citizen', 'Citizen Login (JWT)', 'FAIL', str(e))

new_cid = None
new_code = None

if citizen_token:
    c_headers = {'Authorization': f'Bearer {citizen_token}'}

    # Profile / Me
    r = requests.get(f'{BASE}/auth/me', headers=c_headers)
    record('Citizen', 'Auth /me Profile', 'PASS' if r.status_code == 200 else 'FAIL', r.json().get('data', {}).get('email', ''))

    # Duplicate pre-check
    r = requests.post(f'{BASE}/complaints/check-duplicate', headers=c_headers, json={
        'title': 'Pothole on Main Road',
        'category_id': 7,
        'description': 'Deep crater on MG Road near city hospital'
    })
    dups = r.json().get('data', [])
    record('Citizen', 'Duplicate Detection Pre-check', 'PASS' if r.status_code == 200 else 'FAIL', f'Identified {len(dups)} candidate match(es)')

    # Submit New Complaint
    r = requests.post(f'{BASE}/complaints', headers=c_headers, json={
        'title': 'Non-functional Streetlight at Crossroad',
        'category_id': 8,
        'description': 'Dark lamp post at intersection creating night safety hazards for vehicles.',
        'location_text': 'MG Road 4th Cross, Near Metro Pillar 12',
        'latitude': 12.9716,
        'longitude': 77.5946,
        'priority': 'medium'
    })
    if r.status_code == 201 and r.json().get('data'):
        new_cid = r.json()['data']['id']
        new_code = r.json()['data']['complaint_code']
        record('Citizen', 'Submit New Complaint', 'PASS', f'Generated Code: {new_code} (ID: {new_cid})')
    else:
        record('Citizen', 'Submit New Complaint', 'FAIL', r.text[:80])

    # My Complaints
    r = requests.get(f'{BASE}/complaints/my', headers=c_headers)
    my_c = r.json().get('data', [])
    record('Citizen', 'View My Complaints', 'PASS' if r.status_code == 200 else 'FAIL', f'Listed {len(my_c)} complaint records')

    # Notifications
    r = requests.get(f'{BASE}/notifications', headers=c_headers)
    notifs = r.json().get('data', [])
    record('Citizen', 'Notifications System', 'PASS' if r.status_code == 200 else 'FAIL', f'Retrieved {len(notifs)} notification(s)')

# ==============================================================================
# 3. STAFF MODULE
# ==============================================================================
staff_token = None
try:
    r = requests.post(f'{BASE}/auth/login', json={
        'email': 'vikram.roads@fixnear.gov.in',
        'password': 'StaffPassword123!',
        'role': 'staff'
    })
    if r.status_code == 200 and r.json().get('data', {}).get('token'):
        staff_token = r.json()['data']['token']
        name = r.json()['data']['user']['name']
        dept = r.json()['data']['user'].get('department', 'Roads')
        record('Staff', 'Staff Login (JWT)', 'PASS', f'Logged in as {name} ({dept})')
    else:
        record('Staff', 'Staff Login (JWT)', 'FAIL', r.text[:80])
except Exception as e:
    record('Staff', 'Staff Login (JWT)', 'FAIL', str(e))

if staff_token:
    s_headers = {'Authorization': f'Bearer {staff_token}'}
    # Assigned Complaints
    r = requests.get(f'{BASE}/staff/complaints', headers=s_headers)
    assigned = r.json().get('data', [])
    record('Staff', 'Fetch Assigned Complaints', 'PASS' if r.status_code == 200 else 'FAIL', f'Listed {len(assigned)} active tasks')

# ==============================================================================
# 4. ADMIN MODULE
# ==============================================================================
admin_token = None
try:
    r = requests.post(f'{BASE}/auth/login', json={
        'email': 'admin@fixnear.gov.in',
        'password': 'AdminPassword123!',
        'role': 'admin'
    })
    if r.status_code == 200 and r.json().get('data', {}).get('token'):
        admin_token = r.json()['data']['token']
        name = r.json()['data']['user']['name']
        record('Admin', 'Admin Login (JWT)', 'PASS', f'Logged in as {name}')
    else:
        record('Admin', 'Admin Login (JWT)', 'FAIL', r.text[:80])
except Exception as e:
    record('Admin', 'Admin Login (JWT)', 'FAIL', str(e))

if admin_token:
    a_headers = {'Authorization': f'Bearer {admin_token}'}

    # Analytics
    r = requests.get(f'{BASE}/admin/analytics/summary', headers=a_headers)
    total_c = r.json().get('data', {}).get('total_complaints', 0)
    record('Admin', 'Analytics & KPI Summary', 'PASS' if r.status_code == 200 else 'FAIL', f'Total tracked: {total_c}')

    # List all complaints
    r = requests.get(f'{BASE}/admin/complaints?page=1&limit=10', headers=a_headers)
    total_recs = r.json().get('data', {}).get('total', 0)
    record('Admin', 'Manage All Complaints', 'PASS' if r.status_code == 200 else 'FAIL', f'Active complaints count: {total_recs}')

    # Assign newly created complaint to staff member Vikram Singh (id: 2)
    if new_cid:
        r = requests.put(f'{BASE}/admin/complaints/{new_cid}/assign', headers=a_headers, json={'staff_id': 2})
        record('Admin', 'Assign Complaint to Staff', 'PASS' if r.status_code == 200 else 'FAIL', f'Assigned complaint {new_code} to Staff ID 2')

    # Pending Staff Approvals
    r = requests.get(f'{BASE}/admin/staff/pending', headers=a_headers)
    pending_staff = r.json().get('data', [])
    record('Admin', 'Staff Approval Queue', 'PASS' if r.status_code == 200 else 'FAIL', f'{len(pending_staff)} pending staff requests')

    # CSV Export
    r = requests.get(f'{BASE}/admin/reports/export-csv', headers=a_headers)
    has_csv = r.status_code == 200 and 'complaint_code' in r.text
    record('Admin', 'CSV Report Export', 'PASS' if has_csv else 'FAIL', f'Generated {len(r.text)} bytes CSV stream')

# ==============================================================================
# 5. STAFF STATUS WORKFLOW PROGRESSION
# ==============================================================================
if staff_token and new_cid:
    # Update to In Progress
    r = requests.put(f'{BASE}/staff/complaints/{new_cid}/status', headers=s_headers, json={
        'status': 'In Progress',
        'remarks': 'Field inspection initiated; technician onsite.'
    })
    record('Staff Workflow', 'Status -> In Progress', 'PASS' if r.status_code == 200 else 'FAIL', 'Marked In Progress with dispatch remark')

    # Update to Resolved with resolution notes
    r = requests.put(f'{BASE}/staff/complaints/{new_cid}/status', headers=s_headers, json={
        'status': 'Resolved',
        'remarks': 'Replaced broken LED lamp and secured wiring.',
        'resolution_notes': 'Repaired bulb, replaced fuse component.'
    })
    record('Staff Workflow', 'Status -> Resolved', 'PASS' if r.status_code == 200 else 'FAIL', 'Marked Resolved with completion notes')

# ==============================================================================
# 6. VERIFY AUDIT TIMELINE TRACKING
# ==============================================================================
if new_cid and citizen_token:
    r = requests.get(f'{BASE}/complaints/{new_cid}', headers=c_headers)
    history = r.json().get('data', {}).get('history', [])
    cur_status = r.json().get('data', {}).get('status', '')
    record('Audit Log', 'Complaint History Timeline', 'PASS' if len(history) >= 2 else 'FAIL', f'{len(history)} transitions logged (Current: {cur_status})')

print("=" * 80)
passes = sum(1 for r in results if r['status'] == 'PASS')
total = len(results)
print(f"Total Features Verified: {passes}/{total} Passed ({passes/total*100:.1f}%)")
print("=" * 80)

if passes != total:
    sys.exit(1)
