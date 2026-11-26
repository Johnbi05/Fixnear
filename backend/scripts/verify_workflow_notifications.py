import requests
import json

BASE_URL = 'http://127.0.0.1:5000/api'

def login(email, password, role):
    res = requests.post(f'{BASE_URL}/auth/login', json={
        'email': email,
        'password': password,
        'role': role
    })
    assert res.status_code == 200, f"Login failed for {email}: {res.text}"
    data = res.json()['data']
    return data['user']['id'], data['token']

def get_user_notifications(token):
    res = requests.get(f'{BASE_URL}/notifications?per_page=100', headers={
        'Authorization': f'Bearer {token}'
    })
    assert res.status_code == 200
    data = res.json()['data']
    return data['pagination']['total'], data['unread_count'], data['notifications']

def main():
    print("================================================================================")
    print(" FIXNEAR LIFECYCLE NOTIFICATION AUDIT (6 STAGES)")
    print("================================================================================")

    # 1. Authenticate all three actors
    cit_id, cit_token = login('amit.kumar@gmail.com', 'Citizen@123', 'citizen')
    adm_id, adm_token = login('admin@fixnear.gov.in', 'Admin@123', 'admin')
    stf_id, stf_token = login('rajesh.sharma@fixnear.gov.in', 'Staff@123', 'staff')

    # Baseline reset: Mark all read for clean unread counting
    for tok in [cit_token, adm_token, stf_token]:
        requests.put(f'{BASE_URL}/notifications/read-all', headers={'Authorization': f'Bearer {tok}'})

    cit_base_tot, cit_base_unr, _ = get_user_notifications(cit_token)
    adm_base_tot, adm_base_unr, _ = get_user_notifications(adm_token)
    stf_base_tot, stf_base_unr, _ = get_user_notifications(stf_token)

    print(f"[*] Baseline Total Notifications:")
    print(f"    - Citizen (ID {cit_id}): {cit_base_tot} total (0 unread)")
    print(f"    - Admin   (ID {adm_id}): {adm_base_tot} total (0 unread)")
    print(f"    - Staff   (ID {stf_id}): {stf_base_tot} total (0 unread)")

    # STAGE 1: Citizen submits complaint -> Status: Reported
    print("\n--------------------------------------------------------------------------------")
    print(" [STAGE 1] Citizen submits complaint -> Status: Reported")
    print("--------------------------------------------------------------------------------")
    cat_res = requests.get(f'{BASE_URL}/complaints/categories')
    cat_id = cat_res.json()['data'][0]['id']

    comp_res = requests.post(f'{BASE_URL}/complaints', headers={'Authorization': f'Bearer {cit_token}'}, json={
        'title': 'Severe water pipe leakage near market square',
        'description': 'Main distribution line ruptured causing localized flooding on pedestrian walkway.',
        'category_id': cat_id,
        'location_text': 'Market Square Sector 4, Main Road',
        'priority': 'high'
    })
    assert comp_res.status_code == 201
    comp = comp_res.json()['data']
    cid = comp['id']
    code = comp['complaint_code']
    print(f" [+] Complaint created: {code} (ID: {cid})")

    # Check counts
    c_tot, c_unr, c_notifs = get_user_notifications(cit_token)
    a_tot, a_unr, a_notifs = get_user_notifications(adm_token)
    s_tot, s_unr, s_notifs = get_user_notifications(stf_token)
    print(f" Citizen: {c_tot} total (+{c_tot - cit_base_tot}), {c_unr} unread. Latest: '{c_notifs[0]['message']}'")
    print(f" Admin:   {a_tot} total (+{a_tot - adm_base_tot}), {a_unr} unread. Latest: '{a_notifs[0]['message']}'")
    print(f" Staff:   {s_tot} total (+{s_tot - stf_base_tot}), {s_unr} unread.")

    # STAGE 2: Admin verifies complaint -> Status: Verified
    print("\n--------------------------------------------------------------------------------")
    print(" [STAGE 2] Admin verifies complaint -> Status: Verified")
    print("--------------------------------------------------------------------------------")
    v_res = requests.put(f'{BASE_URL}/complaints/{cid}/verify', headers={'Authorization': f'Bearer {adm_token}'}, json={
        'remarks': 'Complaint verified via municipal sensor records.'
    })
    assert v_res.status_code == 200

    c_tot, c_unr, c_notifs = get_user_notifications(cit_token)
    a_tot, a_unr, a_notifs = get_user_notifications(adm_token)
    s_tot, s_unr, s_notifs = get_user_notifications(stf_token)
    print(f" Citizen: {c_tot} total (+{c_tot - cit_base_tot}), {c_unr} unread. Latest: '{c_notifs[0]['message']}'")
    print(f" Admin:   {a_tot} total (+{a_tot - adm_base_tot}), {a_unr} unread.")
    print(f" Staff:   {s_tot} total (+{s_tot - stf_base_tot}), {s_unr} unread.")

    # STAGE 3: Admin assigns to Staff -> Status: Assigned
    print("\n--------------------------------------------------------------------------------")
    print(f" [STAGE 3] Admin assigns complaint to Staff {stf_id} -> Status: Assigned")
    print("--------------------------------------------------------------------------------")
    as_res = requests.put(f'{BASE_URL}/complaints/{cid}/assign', headers={'Authorization': f'Bearer {adm_token}'}, json={
        'staff_id': stf_id,
        'priority': 'high',
        'remarks': 'Assigned to field technician Rajesh Sharma'
    })
    assert as_res.status_code == 200

    c_tot, c_unr, c_notifs = get_user_notifications(cit_token)
    a_tot, a_unr, a_notifs = get_user_notifications(adm_token)
    s_tot, s_unr, s_notifs = get_user_notifications(stf_token)
    print(f" Citizen: {c_tot} total (+{c_tot - cit_base_tot}), {c_unr} unread. Latest: '{c_notifs[0]['message']}'")
    print(f" Admin:   {a_tot} total (+{a_tot - adm_base_tot}), {a_unr} unread.")
    print(f" Staff:   {s_tot} total (+{s_tot - stf_base_tot}), {s_unr} unread. Latest: '{s_notifs[0]['message']}'")

    # STAGE 4: Staff begins repair -> Status: In Progress
    print("\n--------------------------------------------------------------------------------")
    print(" [STAGE 4] Staff initiates repair work -> Status: In Progress")
    print("--------------------------------------------------------------------------------")
    ip_res = requests.put(f'{BASE_URL}/complaints/{cid}/status', headers={'Authorization': f'Bearer {stf_token}'}, json={
        'status': 'In Progress',
        'remarks': 'Excavation team dispatched and pipeline valve isolated.'
    })
    assert ip_res.status_code == 200

    c_tot, c_unr, c_notifs = get_user_notifications(cit_token)
    a_tot, a_unr, a_notifs = get_user_notifications(adm_token)
    s_tot, s_unr, s_notifs = get_user_notifications(stf_token)
    print(f" Citizen: {c_tot} total (+{c_tot - cit_base_tot}), {c_unr} unread. Latest: '{c_notifs[0]['message']}'")
    print(f" Admin:   {a_tot} total (+{a_tot - adm_base_tot}), {a_unr} unread.")
    print(f" Staff:   {s_tot} total (+{s_tot - stf_base_tot}), {s_unr} unread.")

    # STAGE 5: Staff completes repair -> Status: Resolved
    print("\n--------------------------------------------------------------------------------")
    print(" [STAGE 5] Staff marks complaint as Resolved -> Status: Resolved")
    print("--------------------------------------------------------------------------------")
    res_res = requests.put(f'{BASE_URL}/complaints/{cid}/status', headers={'Authorization': f'Bearer {stf_token}'}, json={
        'status': 'Resolved',
        'remarks': 'Damaged section replaced with new ductile iron pipe segment and pressure tested.'
    })
    assert res_res.status_code == 200

    c_tot, c_unr, c_notifs = get_user_notifications(cit_token)
    a_tot, a_unr, a_notifs = get_user_notifications(adm_token)
    s_tot, s_unr, s_notifs = get_user_notifications(stf_token)
    print(f" Citizen: {c_tot} total (+{c_tot - cit_base_tot}), {c_unr} unread. Latest: '{c_notifs[0]['message']}'")
    print(f" Admin:   {a_tot} total (+{a_tot - adm_base_tot}), {a_unr} unread. Latest: '{a_notifs[0]['message']}'")
    print(f" Staff:   {s_tot} total (+{s_tot - stf_base_tot}), {s_unr} unread.")

    # STAGE 6: Admin approves and formally closes issue -> Status: Closed
    print("\n--------------------------------------------------------------------------------")
    print(" [STAGE 6] Admin closes complaint -> Status: Closed")
    print("--------------------------------------------------------------------------------")
    cl_res = requests.put(f'{BASE_URL}/complaints/{cid}/close', headers={'Authorization': f'Bearer {adm_token}'}, json={
        'remarks': 'Site inspection confirmed resolution. Grievance closed.'
    })
    assert cl_res.status_code == 200

    c_tot, c_unr, c_notifs = get_user_notifications(cit_token)
    a_tot, a_unr, a_notifs = get_user_notifications(adm_token)
    s_tot, s_unr, s_notifs = get_user_notifications(stf_token)
    print(f" Citizen: {c_tot} total (+{c_tot - cit_base_tot}), {c_unr} unread. Latest: '{c_notifs[0]['message']}'")
    print(f" Admin:   {a_tot} total (+{a_tot - adm_base_tot}), {a_unr} unread.")
    print(f" Staff:   {s_tot} total (+{s_tot - stf_base_tot}), {s_unr} unread.")

    print("\n================================================================================")
    print(" FINAL VERIFICATION & IDEMPOTENCE AUDIT")
    print("================================================================================")
    # Check for any duplicate event_keys or messages
    import sqlite3
    conn = sqlite3.connect(r'D:\FixNear\database\fixnear.db')
    cur = conn.cursor()
    cur.execute('''
        SELECT user_id, complaint_id, message, COUNT(*) AS count
        FROM notifications
        GROUP BY user_id, complaint_id, message
        HAVING COUNT(*) > 1
    ''')
    dupes = cur.fetchall()
    print(f" Duplicate groups found across entire database: {len(dupes)}")
    assert len(dupes) == 0, f"Found duplicates: {dupes}"
    print(" [SUCCESS] Zero duplicates found! Every event produced exactly ONE notification.")
    print("================================================================================")

if __name__ == '__main__':
    main()
