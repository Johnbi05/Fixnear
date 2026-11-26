import os
import sys
import sqlite3
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.pdfgen import canvas

# Palette
TEAL = colors.HexColor('#0d9488')
TEAL_DARK = colors.HexColor('#0f766e')
TEAL_LIGHT = colors.HexColor('#f0fdfa')
SLATE_900 = colors.HexColor('#0f172a')
SLATE_700 = colors.HexColor('#334155')
SLATE_500 = colors.HexColor('#64748b')
SLATE_100 = colors.HexColor('#f1f5f9')
GREEN_BADGE = colors.HexColor('#ecfdf5')
GREEN_TEXT = colors.HexColor('#047857')
AMBER_BADGE = colors.HexColor('#fffbeb')
AMBER_TEXT = colors.HexColor('#b45309')
RED_BADGE = colors.HexColor('#fef2f2')
RED_TEXT = colors.HexColor('#b91c1c')

class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        super(NumberedCanvas, self).__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super(NumberedCanvas, self).showPage()
        super(NumberedCanvas, self).save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 8)
        self.setFillColor(SLATE_500)

        # Header (pages after 1)
        if self._pageNumber > 1:
            self.drawString(40, 755, "FixNear — Local Problem Reporting & Complaint Tracking Platform")
            self.drawRightString(572, 755, "User Directory & Access Manifest")
            self.setStrokeColor(SLATE_100)
            self.setLineWidth(0.8)
            self.line(40, 748, 572, 748)

        # Footer (all pages)
        self.setStrokeColor(SLATE_100)
        self.setLineWidth(0.8)
        self.line(40, 42, 572, 42)
        self.drawString(40, 30, f"Generated: {datetime.now().strftime('%B %d, %Y at %I:%M %p')} | Confidential — Municipal Academic Project")
        self.drawRightString(572, 30, f"Page {self._pageNumber} of {page_count}")
        self.restoreState()


def generate_pdf(output_pdf_path):
    db_path = r"D:\FixNear\database\fixnear.db"
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    users = conn.execute("SELECT * FROM users ORDER BY role, id").fetchall()
    conn.close()

    doc = SimpleDocTemplate(
        output_pdf_path,
        pagesize=letter,
        leftMargin=40,
        rightMargin=40,
        topMargin=50,
        bottomMargin=50
    )

    styles = getSampleStyleSheet()

    # Custom typography
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=SLATE_900
    )
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10.5,
        leading=15,
        textColor=TEAL_DARK
    )
    h2_style = ParagraphStyle(
        'SectionH2',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=17,
        textColor=SLATE_900,
        spaceBefore=14,
        spaceAfter=6
    )
    body_style = ParagraphStyle(
        'BodyDark',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=8.5,
        leading=11.5,
        textColor=SLATE_700
    )
    cell_bold = ParagraphStyle(
        'CellBold',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=8.5,
        leading=11.5,
        textColor=SLATE_900
    )
    cell_code = ParagraphStyle(
        'CellCode',
        parent=styles['Normal'],
        fontName='Courier-Bold',
        fontSize=8,
        leading=10.5,
        textColor=TEAL_DARK
    )
    badge_approved = ParagraphStyle(
        'BadgeApproved',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=7.5,
        leading=9.5,
        textColor=GREEN_TEXT
    )
    badge_pending = ParagraphStyle(
        'BadgePending',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=7.5,
        leading=9.5,
        textColor=AMBER_TEXT
    )

    story = []

    # 1. Header Banner
    story.append(Paragraph("FixNear — System User Directory & Access Control Manifest", title_style))
    story.append(Spacer(1, 3))
    story.append(Paragraph("Local Problem Reporting and Complaint Tracking Platform | Comprehensive User Credentials & Roles", subtitle_style))
    story.append(Spacer(1, 10))
    story.append(HRFlowable(width="100%", thickness=1.5, color=TEAL, spaceBefore=0, spaceAfter=12))

    # 2. Executive Metrics Summary Table
    total_users = len(users)
    admins = [u for u in users if u['role'].lower() == 'admin']
    staff_approved = [u for u in users if u['role'].lower() == 'staff' and u['approval_status'] == 'approved']
    staff_pending = [u for u in users if u['role'].lower() == 'staff' and u['approval_status'] == 'pending']
    citizens = [u for u in users if u['role'].lower() == 'citizen']

    summary_data = [
        [
            Paragraph("<b>Total Accounts</b><br/><font size=14 color='#0d9488'><b>{}</b></font>".format(total_users), body_style),
            Paragraph("<b>Administrators</b><br/><font size=14 color='#0d9488'><b>{}</b></font> <font size=7 color='#64748b'>(Max: 1)</font>".format(len(admins)), body_style),
            Paragraph("<b>Active Staff</b><br/><font size=14 color='#0d9488'><b>{}</b></font> <font size=7 color='#64748b'>(Max: 5)</font>".format(len(staff_approved)), body_style),
            Paragraph("<b>Pending Staff</b><br/><font size=14 color='#b45309'><b>{}</b></font> <font size=7 color='#64748b'>(Awaiting)</font>".format(len(staff_pending)), body_style),
            Paragraph("<b>Citizens</b><br/><font size=14 color='#0d9488'><b>{}</b></font> <font size=7 color='#64748b'>(Limit: 3 active)</font>".format(len(citizens)), body_style)
        ]
    ]
    summary_table = Table(summary_data, colWidths=[106, 106, 106, 107, 107])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), TEAL_LIGHT),
        ('BOX', (0, 0), (-1, -1), 1, TEAL),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#ccfbf1')),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 14))

    # Known demo passwords dictionary
    demo_passwords = {
        "admin@fixnear.gov.in": "Admin@123",
        "vikram.roads@fixnear.gov.in": "Staff@123",
        "rajesh.sharma@fixnear.gov.in": "Staff@123",
        "priya.patel@fixnear.gov.in": "Staff@123",
        "amit.kumar@gmail.com": "Citizen@123",
        "sneha.reddy@gmail.com": "Citizen@123",
        "vikram.m@gmail.com": "Citizen@123"
    }

    def format_status_badge(approval, active):
        if approval == 'approved':
            badge_text = "<font color='#047857'><b>Approved</b></font>"
        elif approval == 'pending':
            badge_text = "<font color='#b45309'><b>Pending</b></font>"
        else:
            badge_text = "<font color='#b91c1c'><b>Rejected</b></font>"
        
        act_text = "<font color='#0d9488'>Active</font>" if active else "<font color='#64748b'>Inactive</font>"
        return f"{badge_text}<br/>{act_text}"

    # 3. Administrators Section
    story.append(Paragraph("1. System Administrators (Role: Admin)", h2_style))
    admin_rows = [
        [
            Paragraph("<b>ID</b>", cell_bold),
            Paragraph("<b>Full Name</b>", cell_bold),
            Paragraph("<b>Email Address</b>", cell_bold),
            Paragraph("<b>Phone</b>", cell_bold),
            Paragraph("<b>Department</b>", cell_bold),
            Paragraph("<b>Status</b>", cell_bold),
            Paragraph("<b>Demo Password</b>", cell_bold),
        ]
    ]
    for a in admins:
        pwd = demo_passwords.get(a['email'].lower(), "Encrypted Bcrypt")
        admin_rows.append([
            Paragraph(str(a['id']), body_style),
            Paragraph(a['name'] or 'N/A', cell_bold),
            Paragraph(a['email'], cell_code),
            Paragraph(a['phone'] or 'N/A', body_style),
            Paragraph(a['department'] or 'Administration', body_style),
            Paragraph(format_status_badge(a['approval_status'], a['is_active']), body_style),
            Paragraph(f"<b>{pwd}</b>", cell_bold)
        ])
    admin_table = Table(admin_rows, colWidths=[28, 95, 145, 80, 85, 50, 49])
    admin_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), SLATE_100),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(admin_table)
    story.append(Spacer(1, 14))

    # 4. Staff / Municipal Field Technicians Section
    staff_all = [u for u in users if u['role'].lower() == 'staff']
    story.append(Paragraph("2. Municipal Staff & Field Technicians (Role: Staff)", h2_style))
    staff_rows = [
        [
            Paragraph("<b>ID</b>", cell_bold),
            Paragraph("<b>Full Name</b>", cell_bold),
            Paragraph("<b>Email Address</b>", cell_bold),
            Paragraph("<b>Phone</b>", cell_bold),
            Paragraph("<b>Assigned Department</b>", cell_bold),
            Paragraph("<b>Status</b>", cell_bold),
            Paragraph("<b>Demo Password</b>", cell_bold),
        ]
    ]
    for s in staff_all:
        pwd = demo_passwords.get(s['email'].lower(), "Encrypted (Self-set)")
        staff_rows.append([
            Paragraph(str(s['id']), body_style),
            Paragraph(s['name'] or 'N/A', cell_bold),
            Paragraph(s['email'], cell_code),
            Paragraph(s['phone'] or 'N/A', body_style),
            Paragraph(s['department'] or 'General Maintenance', body_style),
            Paragraph(format_status_badge(s['approval_status'], s['is_active']), body_style),
            Paragraph(f"<b>{pwd}</b>", cell_bold)
        ])
    staff_table = Table(staff_rows, colWidths=[28, 95, 145, 80, 85, 50, 49])
    staff_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), SLATE_100),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(staff_table)
    story.append(Spacer(1, 14))

    # 5. Citizens Section
    story.append(Paragraph("3. Registered Citizens (Role: Citizen)", h2_style))
    citizen_rows = [
        [
            Paragraph("<b>ID</b>", cell_bold),
            Paragraph("<b>Full Name</b>", cell_bold),
            Paragraph("<b>Email Address</b>", cell_bold),
            Paragraph("<b>Phone</b>", cell_bold),
            Paragraph("<b>Role / Type</b>", cell_bold),
            Paragraph("<b>Status</b>", cell_bold),
            Paragraph("<b>Demo Password</b>", cell_bold),
        ]
    ]
    for c in citizens:
        pwd = demo_passwords.get(c['email'].lower(), "Encrypted (Self-set)")
        citizen_rows.append([
            Paragraph(str(c['id']), body_style),
            Paragraph(c['name'] or 'N/A', cell_bold),
            Paragraph(c['email'], cell_code),
            Paragraph(c['phone'] or 'N/A', body_style),
            Paragraph("Citizen Portal", body_style),
            Paragraph(format_status_badge(c['approval_status'], c['is_active']), body_style),
            Paragraph(f"<b>{pwd}</b>", cell_bold)
        ])
    citizen_table = Table(citizen_rows, colWidths=[28, 95, 145, 80, 85, 50, 49])
    citizen_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), SLATE_100),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(citizen_table)
    story.append(Spacer(1, 16))

    # 6. System Policies & Security Credentials Card
    policy_data = [
        [
            Paragraph("<b>System Capacity & Access Control Parameters</b>", cell_bold),
            Paragraph("<b>Configuration Value</b>", cell_bold)
        ],
        [
            Paragraph("Admin Setup Code (Required for Administrator Onboarding)", body_style),
            Paragraph("<b>FIXNEAR-ADMIN-2026-SETUP</b>", cell_code)
        ],
        [
            Paragraph("Maximum Active Administrators Allowed (`MAX_ADMINS`)", body_style),
            Paragraph("<b>1 Administrator</b> (Single Super Admin)", body_style)
        ],
        [
            Paragraph("Maximum Active Approved Staff Allowed (`MAX_STAFF`)", body_style),
            Paragraph("<b>5 Technicians</b>", body_style)
        ],
        [
            Paragraph("Maximum Active Citizens Allowed (`MAX_CITIZENS`)", body_style),
            Paragraph("<b>3 Active Citizens</b> (Cap limit enforcement)", body_style)
        ],
        [
            Paragraph("Maximum Pending Staff Queue (`MAX_PENDING_STAFF`)", body_style),
            Paragraph("<b>10 Pending Requests</b>", body_style)
        ],
        [
            Paragraph("Cryptographic Password Encryption", body_style),
            Paragraph("<b>bcrypt</b> (Blowfish salted key derivation, cost=12)", body_style)
        ],
        [
            Paragraph("Session Authentication Method", body_style),
            Paragraph("<b>JWT (JSON Web Token)</b> with server-side revocation table", body_style)
        ]
    ]
    policy_table = Table(policy_data, colWidths=[270, 262])
    policy_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), SLATE_100),
        ('BOX', (0, 0), (-1, -1), 1, TEAL),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
    ]))
    story.append(KeepTogether([
        Paragraph("4. Platform Access Rules & Security Policies", h2_style),
        policy_table
    ]))

    # Build PDF with footer canvas
    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"[SUCCESS] PDF generated at: {output_pdf_path}")

if __name__ == '__main__':
    out_d = r"D:\FixNear\docs\FixNear_User_Directory_Staff_Citizen_Admin.pdf"
    out_c = r"C:\Users\singa\FixNear\docs\FixNear_User_Directory_Staff_Citizen_Admin.pdf"
    os.makedirs(os.path.dirname(out_d), exist_ok=True)
    os.makedirs(os.path.dirname(out_c), exist_ok=True)
    generate_pdf(out_d)
    generate_pdf(out_c)

