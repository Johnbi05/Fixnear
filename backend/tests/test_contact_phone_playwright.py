import re
import pytest
from playwright.sync_api import Page, expect

def test_complaint_form_citizen_prefill_and_consent(page: Page):
    """
    Test citizen complaint reporting flow:
      1. Login as citizen Amit Kumar (+91 98765 43214).
      2. Navigate to /report.
      3. Verify 'Phone number' is prefilled with profile phone.
      4. Verify help text is displayed.
      5. Verify 'I agree that staff may call me' checkbox is unchecked by default.
      6. Enter optional landmark: 'Near Gate 4, opposite temple'.
      7. Tick consent checkbox and submit complaint.
    """
    # 1. Login as citizen
    page.goto('http://127.0.0.1:5173/login', wait_until='networkidle')
    page.locator('[role="radio"]:has-text("Citizen")').click()
    page.locator('input[type="email"]').fill('amit.kumar@gmail.com')
    page.locator('input[type="password"]').fill('Citizen@123')
    page.locator('button[type="submit"]:has-text("Sign In")').click()

    # Wait for Citizen Dashboard
    expect(page.locator('text=Welcome back, Amit Kumar')).to_be_visible()

    # 2. Navigate to /report
    page.goto('http://127.0.0.1:5173/report', wait_until='networkidle')
    expect(page.locator('h1')).to_contain_text('Report a Local Problem')

    # 3. Check Phone Number is prefilled
    phone_input = page.locator('input[name="contact_phone"]')
    expect(phone_input).to_be_visible()
    assert '+91 98765 43214' in phone_input.input_value() or '9876543214' in phone_input.input_value()

    # 4. Check Help text
    expect(page.locator('text=Your number is shared only with the staff handling your complaint')).to_be_visible()

    # 5. Check Consent checkbox is unchecked by default
    consent_checkbox = page.locator('input[name="call_consent"]')
    expect(consent_checkbox).not_to_be_checked()

    # 6. Fill form details
    page.locator('input[name="title"]').fill('Damaged pavement edge causing pedestrian hazard')
    page.locator('textarea[name="description"]').fill('Pavement edge concrete has chipped off exposing sharp rebar.')
    page.locator('input[name="address"]').fill('Koramangala 5th Block, 100ft Road')

    landmark_input = page.locator('input[name="landmark"]')
    expect(landmark_input).to_be_visible()
    landmark_input.fill('Near Gate 4, opposite temple')

    # 7. Check consent and submit
    consent_checkbox.check()
    expect(consent_checkbox).to_be_checked()

    page.locator('button:has-text("Submit Complaint")').click()

    # Handle duplicate warning modal if triggered
    try:
        modal_btn = page.locator('button:has-text("Submit Anyway")')
        modal_btn.wait_for(state='visible', timeout=2000)
        modal_btn.click()
    except Exception:
        pass

    # Wait for success screen
    expect(page.locator('text=Complaint Successfully Registered!')).to_be_visible()


def test_staff_screen_reporter_phone_call_and_call_note(page: Page):
    """
    Test staff detail view:
      1. Login as staff Vikram Verma (Roads & Streetlights).
      2. Navigate to assigned complaint FN-2026-00008 (In Progress).
      3. Verify 'Reporter phone' is visible with unmasked number.
      4. Verify 'Call' button (tel: link) and 'Copy' button are visible.
      5. Click 'Copy' button and verify 'Copied!' tooltip appears.
      6. Enter call note and submit -> note appears in timeline.
      7. Navigate to closed complaint FN-2026-00001 -> number is masked (+91 98765 *****).
    """
    # 1. Login as staff with fresh session
    page.goto('http://127.0.0.1:5173/login', wait_until='networkidle')
    page.evaluate('() => { localStorage.clear(); sessionStorage.clear(); }')
    page.goto('http://127.0.0.1:5173/login', wait_until='networkidle')
    page.locator('[role="radio"]:has-text("Staff")').click()
    page.locator('input[type="email"]').fill('vikram.roads@fixnear.gov.in')
    page.locator('input[type="password"]').fill('Staff@123')
    page.locator('button[type="submit"]:has-text("Sign In")').click()

    # Wait for Staff Dashboard
    expect(page.locator('text=Staff Field Operations Console')).to_be_visible()

    # 2. Open assigned complaint FN-2026-00008 (In Progress)
    page.goto('http://127.0.0.1:5173/complaints/FN-2026-00008', wait_until='networkidle')
    expect(page.locator('text=Cave-in of tar surface near drainage trench')).to_be_visible()

    # 3. Check Reporter Contact Details Card
    expect(page.locator('text=Reporter Contact Details')).to_be_visible()
    expect(page.locator('text=Reporter phone')).to_be_visible()
    expect(page.locator('text=+919876543215')).to_be_visible()

    # 4. Check Call & Copy buttons
    call_btn = page.locator('a:has-text("Call")')
    expect(call_btn).to_be_visible()
    assert call_btn.get_attribute('href') == 'tel:+919876543215'

    copy_btn = page.locator('button:has-text("Copy")')
    expect(copy_btn).to_be_visible()

    # 5. Click Copy button and verify feedback
    copy_btn.click()
    expect(page.locator('text=Copied!')).to_be_visible()

    # 6. Record a Call Note
    call_note_input = page.locator('input[placeholder*="Exact address"]')
    expect(call_note_input).to_be_visible()
    call_note_input.fill('Spoke to reporter: house is located behind Shiva Temple arch')
    page.locator('button:has-text("Save Note")').click()

    # Verify Call note appears in Timeline
    expect(page.locator('text=[Call Note] Spoke to reporter: house is located behind Shiva Temple arch')).to_be_visible()

    # 7. Check Closed complaint masking for staff: FN-2026-00001
    page.goto('http://127.0.0.1:5173/complaints/FN-2026-00001', wait_until='networkidle')
    expect(page.locator('text=Dangerous pothole near MG Road Metro Pillar 142')).to_be_visible()
    expect(page.locator('text=Reporter phone')).to_be_visible()
    expect(page.locator('text=+91 98765 *****')).to_be_visible()
    expect(page.locator('text=Complaint closed: contact number masked for privacy.')).to_be_visible()
    # Call button should NOT be rendered when masked
    expect(page.locator('a:has-text("Call")')).not_to_be_visible()


def test_guest_complaint_form_phone_required_and_submission(page: Page):
    """
    Test unauthenticated guest complaint submission:
      1. Visit /report as unauthenticated guest.
      2. Verify Phone number field is marked required (*).
      3. Fill title, description, address, but leave phone blank -> validation error shown.
      4. Enter fake phone '9999999999' -> fake number validation error shown.
      5. Enter valid phone '9876543214', landmark, tick call consent, and submit.
      6. Verify complaint registers successfully and shows reference code.
    """
    page.goto('http://127.0.0.1:5173/login', wait_until='networkidle')
    page.evaluate('() => { localStorage.clear(); sessionStorage.clear(); }')
    page.goto('http://127.0.0.1:5173/report', wait_until='networkidle')
    expect(page.locator('h1')).to_contain_text('Report a Local Problem')

    # Phone number field shows required asterisk for guest
    expect(page.locator('text=Phone number *')).to_be_visible()

    # Fill mandatory fields
    page.locator('input[name="title"]').fill('Overflowing community garbage bin')
    page.locator('textarea[name="description"]').fill('Garbage bin has been overflowing for 3 days onto the pedestrian road.')
    page.locator('input[name="address"]').fill('Commercial Street, Ward 22')

    # Try submit without phone
    page.locator('button:has-text("Submit Complaint")').click()
    expect(page.locator('text=Phone number is required for guest complaints.')).to_be_visible()

    # Try submit with fake phone
    phone_input = page.locator('input[name="contact_phone"]')
    phone_input.fill('9999999999')
    page.locator('button:has-text("Submit Complaint")').click()
    expect(page.locator('text=Please enter a valid, active phone number.')).to_be_visible()

    # Enter valid Indian mobile number and landmark
    phone_input.fill('+91 98765 43214')
    page.locator('input[name="landmark"]').fill('Opposite Commercial Street Police Booth')
    page.locator('input[name="call_consent"]').check()

    page.locator('button:has-text("Submit Complaint")').click()
    try:
        modal_btn = page.locator('button:has-text("Submit Anyway")')
        modal_btn.wait_for(state='visible', timeout=2000)
        modal_btn.click()
    except Exception:
        pass
    expect(page.locator('text=Complaint Successfully Registered!')).to_be_visible()

