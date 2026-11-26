import pytest
from playwright.sync_api import Page, expect

def test_landing_page_banner_responsive_and_content(page: Page):
    """
    Verify the new civic CTA banner across viewports:
    - Content: Heading, description, primary button, secondary button.
    - Removal of old chip, demo wording, and Open Demo Portals link.
    - Responsiveness at 1280px (desktop), 768px (tablet), and 360px (mobile).
    - Ensures no horizontal overflow/scroll across all breakpoints.
    """
    viewports = [
        ('Desktop (1280px)', 1280, 800),
        ('Tablet (768px)', 768, 1024),
        ('Mobile (360px)', 360, 800)
    ]

    for label, width, height in viewports:
        page.set_viewport_size({'width': width, 'height': height})
        page.goto('http://127.0.0.1:5173/', wait_until='networkidle')

        # 1. Verify new civic call-to-action content
        cta_section = page.locator('section:has(h2:has-text("See a problem in your area?"))')
        expect(cta_section).to_be_visible()

        heading = cta_section.locator('h2:has-text("See a problem in your area?")')
        expect(heading).to_be_visible()

        subtext = cta_section.locator('text=Report it in a minute and follow every step until it is resolved.')
        expect(subtext).to_be_visible()

        # Primary button "Report an Issue"
        report_btn = cta_section.locator('a:has-text("Report an Issue")')
        expect(report_btn).to_be_visible()
        # When unauthenticated, links to /login; when signed in, links to /report
        href = report_btn.get_attribute('href') or ''
        assert '/login' in href or '/report' in href

        # Secondary button "Track a Complaint"
        track_btn = cta_section.locator('a:has-text("Track a Complaint")')
        expect(track_btn).to_be_visible()
        assert (track_btn.get_attribute('href') or '').endswith('/tracker')

        # 2. Verify complete removal of student / demo banner text
        page_html = page.content()
        assert 'Final-Year B.Tech Computer Science & Engineering Project' not in page_html
        assert 'Ready to explore FixNear in action?' not in page_html
        assert 'Open Demo Portals' not in page_html

        # 3. Verify no horizontal overflow/scroll
        overflow = page.evaluate('() => document.documentElement.scrollWidth > window.innerWidth')
        scroll_width = page.evaluate('() => document.documentElement.scrollWidth')
        window_width = page.evaluate('() => window.innerWidth')
        assert not overflow, f"Horizontal scrollbar detected at {label}: scrollWidth={scroll_width} > innerWidth={window_width}"

    print("All responsive viewports (1280px, 768px, 360px) verified with zero horizontal overflow.")
