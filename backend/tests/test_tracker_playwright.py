import re
import pytest
from playwright.sync_api import Page, expect

def test_tracker_ui_end_to_end(page: Page):
    """
    Playwright UI verification for the modernized Public Complaint Tracker.
    Verifies:
      1. New plain wording: Title "Track Your Complaint", badge "Check your complaint status",
         subtext, placeholder "Example: FN-2026-00001", button "Check Status".
      2. Four short help links present: "Where is my code?", "Lost your code?", "Not reported yet?", "Check if your problem is already reported".
      3. Try an example shows ONLY two codes: FN-2026-00001 and FN-2026-00002.
      4. Empty input validation: "Please type your complaint code".
      5. Tracking known code FN-2026-00001 renders simple steps with ticks: Received, Checked, Given to a worker, Work started, Fixed, Closed.
      6. Unknown code shows "We could not find this code. Check it and try again." and button does not get stuck.
      7. Privacy assurance: strictly no citizen names, emails, phones, or staff details.
    """
    # 1. Navigate to Public Tracker
    page.goto('http://127.0.0.1:5173/tracker', wait_until='networkidle')
    expect(page.locator('h1')).to_contain_text('Track Your Complaint')
    expect(page.locator('text=Check your complaint status')).to_be_visible()

    search_input = page.locator('input[placeholder="Example: FN-2026-00001"]')
    expect(search_input).to_be_visible()
    track_btn = page.locator('button:has-text("Check Status")')
    expect(track_btn).to_be_visible()

    # 2. Check four help links
    expect(page.locator('text=Where is my code?')).to_be_visible()
    expect(page.locator('text=Lost your code?')).to_be_visible()
    expect(page.locator('text=Not reported yet?')).to_be_visible()
    expect(page.locator('text=Check if your problem is already reported')).to_be_visible()

    # 3. Check Try an example shows ONLY two codes
    example_section = page.locator('text=Try an example:')
    expect(example_section).to_be_visible()
    expect(page.locator('button:has-text("FN-2026-00001")')).to_be_visible()
    expect(page.locator('button:has-text("FN-2026-00002")')).to_be_visible()
    # Ensure removed sample codes are absent
    page_text = page.locator('body').inner_text()
    assert 'FN-2026-5' not in page_text
    assert 'FN-2026-00005' not in page_text

    # 4. Empty input validation
    search_input.fill('')
    track_btn.click()
    expect(page.locator('text=Please type your complaint code')).to_be_visible()

    # 5. Track known complaint FN-2026-00001 by clicking example button
    page.locator('button:has-text("FN-2026-00001")').click()

    # Wait for results card
    expect(page.get_by_text("FN-2026-00001", exact=True)).to_be_visible(timeout=5000)
    expect(page.locator('text=Dangerous pothole near MG Road')).to_be_visible()
    expect(page.get_by_text("Closed").first).to_be_visible()

    # Verify Steps with plain words rendered
    expect(page.locator('text=Progress Steps')).to_be_visible()
    expect(page.locator('text=Received')).to_be_visible()
    expect(page.locator('text=Checked')).to_be_visible()
    expect(page.locator('text=Given to a worker')).to_be_visible()
    expect(page.locator('text=Work started')).to_be_visible()
    expect(page.locator('text=Fixed')).to_be_visible()

    # Verify Privacy: Citizen details and staff contacts are NOT shown
    body_text = page.locator('body').inner_text()
    assert 'citizen@fixnear.gov' not in body_text
    assert 'citizen@test.com' not in body_text
    assert 'rajesh@fixnear.gov' not in body_text
    assert '+91 98765 43214' not in body_text

    # 6. Invalid/Unknown code: verify 404 message and loading button reset
    search_input.fill('FN-2026-99999')
    track_btn.click()

    not_found_msg = page.locator('text=We could not find this code. Check it and try again.')
    expect(not_found_msg).to_be_visible(timeout=5000)

    # Ensure button does NOT stay disabled or stuck on loading
    expect(track_btn).to_be_enabled()
    expect(track_btn).to_have_text('Check Status')

def test_registration_password_and_email_ui(page: Page):
    """
    Playwright UI verification for Register Page & Navigation:
      1. Top navbar contains 'Register' next to 'Sign In'.
      2. Login page has 'Sign in as' selector and 'New here? Register as <role>' link following role.
      3. Register page password live requirement checklist & strength bar.
      4. Email typo suggestion banner on typing typo domain (e.g. gmai.com).
      5. Submit button disabled until valid.
      6. Staff registration shows pending application notice.
    """
    # 1. Verify Top Navbar has Register next to Sign In
    page.goto('http://127.0.0.1:5173/', wait_until='networkidle')
    register_nav = page.locator('header a:has-text("Register")')
    signin_nav = page.locator('header a:has-text("Sign In")')
    expect(register_nav).to_be_visible()
    expect(signin_nav).to_be_visible()

    # 2. Check Login page role selection and dynamic 'New here? Register as <role>'
    page.goto('http://127.0.0.1:5173/login', wait_until='networkidle')
    expect(page.locator('text=Sign in as')).to_be_visible()
    expect(page.locator('text=New here? Register as Citizen')).to_be_visible()
    
    # Click Staff role
    page.locator('[role="radio"]:has-text("Staff")').click()
    expect(page.locator('text=New here? Register as Staff')).to_be_visible()

    # Click Admin role
    page.locator('[role="radio"]:has-text("Admin")').click()
    expect(page.locator('text=New here? Register as Admin')).to_be_visible()

    # Click the dynamic register link for Admin -> opens /register?role=admin
    page.locator('text=Register as Admin').click()
    page.wait_for_url('**/register?role=admin')
    expect(page.locator('text=Create your account as Administrator')).to_be_visible()
    expect(page.locator('label:has-text("Administrator Setup Code")')).to_be_visible()

    # 3. Test Citizen Registration flow
    page.goto('http://127.0.0.1:5173/register?role=citizen', wait_until='networkidle')
    expect(page.locator('h2')).to_contain_text('Register for FixNear')

    submit_btn = page.locator('button[type="submit"]')
    # Submit must be disabled initially
    expect(submit_btn).to_be_disabled()

    # Fill name
    page.locator('input[name="full_name"]').fill('Pooja Patel')

    # Type typo email and blur
    email_input = page.locator('input[name="email"]')
    email_input.fill('pooja@gmai.com')
    page.locator('input[name="full_name"]').click() # triggers blur

    # Expect typo suggestion banner
    expect(page.locator('text=Did you mean')).to_be_visible(timeout=5000)
    expect(page.locator('text=pooja@gmail.com')).to_be_visible()

    # Click 'Use suggestion'
    page.locator('button:has-text("Use suggestion")').click()
    expect(email_input).to_have_value('pooja@gmail.com')

    # Type password and observe live checklist
    pwd_input = page.locator('#reg-password')
    pwd_input.fill('Pass1234') # 8 chars, upper, lower, digit, no space
    expect(page.locator('text=Password Strength:')).to_be_visible()
    expect(page.locator('text=8 to 64 characters')).to_be_visible()

    # Confirm password mismatch
    confirm_pwd = page.locator('#reg-confirm-password')
    confirm_pwd.fill('DifferentPass123')
    expect(page.locator('text=Passwords do not match.')).to_be_visible()
    expect(submit_btn).to_be_disabled()

    # Match confirm password -> submit enables
    confirm_pwd.fill('Pass1234')
    expect(page.locator('text=Passwords do not match.')).not_to_be_visible()
    expect(submit_btn).to_be_enabled()

    # 4. Test Staff Registration flow & Pending message
    page.goto('http://127.0.0.1:5173/register?role=staff', wait_until='networkidle')
    expect(page.locator('label:has-text("Department / Problem Category")')).to_be_visible()

    page.locator('input[name="full_name"]').fill('Kunal Technician')
    page.locator('input[name="email"]').fill('kunal.tech.ui@fixnear.gov.in')
    page.locator('select[name="department"]').select_option('Water & Drainage')
    page.locator('#reg-password').fill('Password@123')
    page.locator('#reg-confirm-password').fill('Password@123')

    staff_submit = page.locator('button:has-text("Submit Staff Application")')
    expect(staff_submit).to_be_enabled()
    staff_submit.click()

    # Verify pending confirmation message
    expect(page.locator('text=Request sent. The administrator must approve your account before you can sign in.')).to_be_visible(timeout=5000)
    expect(page.locator('text=Return to Sign In')).to_be_visible()
