import time
import pytest
import requests
from playwright.sync_api import Page, expect

def test_notification_flow_and_toast(page: Page):
    """
    Playwright E2E test verifying notification bell, deduplication, and toast:
      1. Login as Citizen (amit.kumar@gmail.com).
      2. Ensure clean slate by marking all existing notifications as read.
      3. Change complaint status to Verified via Admin API.
      4. Verify that exactly ONE toast notification appears on the page.
      5. Verify that the unread badge updates to 1.
      6. Open the bell dropdown and click 'Mark all read'.
      7. Verify the badge immediately clears to 0.
    """
    # 1. Login as Citizen
    page.goto('http://127.0.0.1:5173/login', wait_until='networkidle')
    
    page.locator('input[type="email"]').fill('amit.kumar@gmail.com')
    page.locator('input[type="password"]').fill('Citizen@123')
    page.locator('button:has-text("Sign In")').click()

    # Wait for navigation to Citizen dashboard
    page.wait_for_url('**/dashboard', timeout=10000)
    bell_btn = page.locator('#notifications-bell-btn')
    expect(bell_btn).to_be_visible(timeout=5000)

    # 2. Open notification dropdown and click 'Mark all read' to establish zero-unread baseline
    bell_btn.click()
    page.wait_for_timeout(300)

    mark_all_btn = page.locator('button:has-text("Mark all read")')
    if mark_all_btn.is_visible():
        mark_all_btn.click()
        page.wait_for_timeout(500)

    # Close dropdown by clicking bell again
    bell_btn.click()
    page.wait_for_timeout(300)

    # Confirm badge is cleared
    badge = page.locator('#notifications-unread-badge')
    expect(badge).to_have_count(0)

    # 3. Create a unique complaint as Citizen, and advance status to Verified via Admin
    # Citizen login via API
    cit_login = requests.post('http://127.0.0.1:5000/api/auth/login', json={
        'email': 'amit.kumar@gmail.com',
        'password': 'Citizen@123',
        'role': 'citizen'
    })
    assert cit_login.status_code == 200
    cit_token = cit_login.json()['data']['token']

    # Get valid category
    cat_res = requests.get('http://127.0.0.1:5000/api/complaints/categories')
    assert cat_res.status_code == 200
    cat_id = cat_res.json()['data'][0]['id']

    # Submit complaint
    unique_ts = int(time.time())
    comp_res = requests.post(
        'http://127.0.0.1:5000/api/complaints',
        headers={'Authorization': f'Bearer {cit_token}'},
        json={
            'title': f'Playwright Test Issue {unique_ts}',
            'description': 'Water stagnation test description for Playwright validation',
            'category_id': cat_id,
            'location_text': 'MG Road Metro Pillar 140',
            'priority': 'medium'
        }
    )
    assert comp_res.status_code == 201
    comp_data = comp_res.json()['data']
    complaint_id = comp_data['id']
    complaint_code = comp_data['complaint_code']

    # Clear notifications up to creation so we strictly test the status change event
    requests.put(
        'http://127.0.0.1:5000/api/notifications/read-all',
        headers={'Authorization': f'Bearer {cit_token}'}
    )
    # Refresh frontend state so lastSeenIdRef catches up
    page.evaluate("window.dispatchEvent(new CustomEvent('fixnear:refresh-notifications'))")
    page.wait_for_timeout(500)
    expect(badge).to_have_count(0)

    # Admin Login to advance status
    admin_login = requests.post('http://127.0.0.1:5000/api/auth/login', json={
        'email': 'admin@fixnear.gov.in',
        'password': 'Admin@123',
        'role': 'admin'
    })
    assert admin_login.status_code == 200
    admin_token = admin_login.json()['data']['token']

    # Advance status from Reported -> Verified
    verify_res = requests.put(
        f'http://127.0.0.1:5000/api/complaints/{complaint_id}/verify',
        headers={'Authorization': f'Bearer {admin_token}'},
        json={
            'remarks': 'Field verified by admin for Playwright test'
        }
    )
    assert verify_res.status_code == 200

    # 4. Trigger frontend notification refresh
    page.evaluate("window.dispatchEvent(new CustomEvent('fixnear:refresh-notifications'))")

    # 5. Expect exactly ONE notification toast to appear
    toast = page.locator('.notification-toast')
    expect(toast).to_be_visible(timeout=5000)
    assert toast.count() == 1, f"Expected exactly 1 toast, found {toast.count()}"
    expect(toast).to_contain_text(complaint_code)

    # Dispatch another refresh to prove duplicate toasts are suppressed
    page.evaluate("window.dispatchEvent(new CustomEvent('fixnear:refresh-notifications'))")
    page.wait_for_timeout(500)
    assert toast.count() == 1, f"Toast count must stay 1 after second poll, got {toast.count()}"

    # 6. Verify unread badge count shows exactly 1
    expect(badge).to_be_visible()
    expect(badge).to_have_text('1')

    # 7. Open notifications dropdown, verify the notification is in the list
    bell_btn.click()
    page.wait_for_timeout(300)
    notif_item = page.locator(f'div:has-text("{complaint_code}")').first
    expect(notif_item).to_be_visible()

    # 8. Click 'Mark all read' and verify unread badge disappears immediately
    mark_all = page.locator('button:has-text("Mark all read")')
    expect(mark_all).to_be_visible()
    mark_all.click()

    # Badge should now disappear immediately
    expect(badge).to_have_count(0)

