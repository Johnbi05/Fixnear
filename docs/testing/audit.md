# FixNear — Comprehensive Phase 1 Technical Audit Report

**Date of Execution**: October 27, 2026  
**Environment**: Windows 11, Node.js v20+, Python 3.12.10  
**Stack**: React 18 (Vite 5.4.21), Flask 3.0.3, SQLite 3 / MySQL 8.0, REST, JWT, Pytest 8.2.2, Playwright 1.64.1  
**Color Theme**: Civic Teal (`#0d9488` primary, `#0f766e` hover, `#f0fdfa` background)

---

## 1. Executive Summary

This independent audit inspects and evaluates the complete **FixNear** codebase against the project abstract, required working rules, 13 known bug areas (B1–B13), and 15 target features (F1–F15).

All 37 existing automated tests in the test suite (`backend/tests/`) were executed against the active backend (`http://127.0.0.1:5000`) and frontend dev server (`http://127.0.0.1:5173`) with a **100% pass rate (37 passed in 86.41s)**.

---

## 2. Feature Verification Audit (F1 – F15)

| ID | Feature Scope | Status | Evidence from Running & Inspection | Gap / Defect Notes |
| :--- | :--- | :---: | :--- | :--- |
| **F1** | **Login & Authentication**<br>- One "Sign in as" selector above email<br>- Backend verifies role (403 on mismatch)<br>- Redirect by role<br>- No false session banner<br>- Axios 401 ignores `/auth/login` and `/auth/register` | **EXISTS** | - `LoginPage.jsx`: Single role radiogroup (Citizen, Staff, Admin) above email.<br>- `POST /api/auth/login` role mismatch returns `403 Forbidden` (`test_login_role_mismatch_returns_403` PASSED).<br>- Role-based redirection verified to `/citizen/dashboard`, `/staff/dashboard`, `/admin/dashboard`.<br>- `api.js` ignores `/login`, `/register`, `/tracker` from redirecting on 401. | Fully functional. |
| **F2** | **Registration & Limits**<br>- Citizen (immediate, `MAX_CITIZENS`)<br>- Staff (`pending`, Admin Approve/Reject, `MAX_STAFF`)<br>- Admin (setup code, `MAX_ADMINS`)<br>- "Register as \<role\>" follows selected role<br>- Pending/rejected staff login messages | **PARTIAL** | - Backend endpoints exist: `/api/auth/register/citizen`, `/api/auth/register/staff`, `/api/auth/register/admin`.<br>- Enforces `MAX_CITIZENS` (3), `MAX_ADMINS` (1), and `ADMIN_SETUP_CODE` with `hmac.compare_digest`.<br>- Pending staff accounts receive distinct 403 on login.<br>- `RegisterPage.jsx` supports all roles via URL query `?role=`. | **Gap**: `LoginPage.jsx` currently has no registration link pointing to `/register?role=<role>`, so users cannot navigate to register from login. Active citizen count in DB is currently 7, exceeding limit of 3. |
| **F3** | **Complaint Submission & Tracking ID**<br>- Unique ID format (`FN-YYYY-NNNNN`)<br>- Success screen with Copy button<br>- My Complaints list<br>- Notifications & detail timeline | **PARTIAL** | - Image validation (UUID storage, extension check) works.<br>- Format `FN-2026-00001` to `FN-2026-99999` unified.<br>- Citizen dashboard and detail timelines render.<br>- `ReportComplaintPage.jsx` renders success screen with tracking code. | **Gap**: Success screen displays `complaint_code`, but is missing the one-click **Copy button**. |
| **F4** | **Public Grievance Tracker**<br>- Works without login<br>- Privacy-safe fields only (redacted PII)<br>- Never hangs (loading reset in finally, 10s timeout, clear not-found)<br>- Help text explaining code format<br>- "Forgot my code?" phone recovery | **PARTIAL** | - `GET /api/public/track/<code>` works unauthenticated (`test_known_code_returns_safe_fields_only` PASSED).<br>- Accepts `FN-2026-5`, `FN-2026-0005`, `FN-2026-00005`.<br>- Rate limited to 30 req/min.<br>- `PublicTrackerPage.jsx` has 10s timeout, clear error states. | **Gap**: "Forgot my code?" recovery by phone (rate-limited code lookup returning only codes for verified phone) is missing. |
| **F5** | **Guest Reporting**<br>- Without login (`POST /api/public/complaints`)<br>- Public `/report` view<br>- Rate limit, honeypot, captcha challenge<br>- Guest columns (`guest_name`, `guest_email`, `guest_phone`)<br>- Does not count against `MAX_CITIZENS` | **MISSING** | - Neither `POST /api/public/complaints` nor guest reporting flow on `/report` currently exists.<br>- `/report` route in `App.jsx` currently redirects to login if unauthenticated (`ProtectedRoute allowedRoles={['citizen']}`). | Needs backend guest endpoint, schema columns, rate limit, honeypot, and frontend guest toggle. |
| **F6** | **Public Reported Issues (`/issues`)**<br>- Public feed of verified/open civic issues<br>- Keyword, area, category, status filters<br>- Privacy safe, excludes Rejected & duplicate-of<br>- "I have the same issue" voting (hashed voter token, same_issue_count) | **MISSING** | - The `/issues` page does not exist in `frontend/src/App.jsx`.<br>- Only a basic 3-item recent feed exists on the landing page (`/api/complaints/public/recent`).<br>- No community "same issue" voting mechanism exists in database or API. | Needs `/issues` page, search/filter bar, voting endpoint, and `same_issue_count` column. |
| **F7** | **Duplicate Detection Protocol**<br>- Pre-check BEFORE saving (`POST /api/complaints/check-duplicate`)<br>- Worded "possible duplicate"<br>- "This is the same issue" vs "Submit anyway"<br>- Admin can link (`duplicate_of`) or keep separate | **PARTIAL** | - Backend `/api/complaints/check-duplicate` calculates title/category/location similarity.<br>- Modal appears in `ReportComplaintPage.jsx` showing matching candidates.<br>- Admin can view and link duplicates in Admin Dashboard. | **Gap**: Does not support guest users (tied to citizen auth). Modal lacks explicit dual actions: "This is the same issue" (upvote existing) vs "Submit anyway" (create separate). |
| **F8** | **Strict Workflow State Machine**<br>- Strict transitions (`Reported` -> `Verified`/`Rejected` -> `Assigned` -> `In Progress` -> `Resolved` -> `Closed`)<br>- History logged: `old_status`, `new_status`, `changed_by`, `remarks`, `changed_at`<br>- Invalid transitions rejected (400) | **EXISTS** | - Tested via `test_full_complaint_lifecycle` (PASSED).<br>- `complaint_routes.py` enforces status prerequisites on `/verify`, `/reject`, `/assign`, `/status`, `/close`.<br>- `complaint_status_history` logs all transition metadata. | Fully functional. |
| **F9** | **Role-Based Workflows (Staff & Admin)**<br>- Staff sees ONLY assigned complaints<br>- Staff moves `In Progress` -> `Resolved` with remarks and proof image<br>- Admin verifies, rejects, assigns, closes | **EXISTS** | - `GET /api/staff/complaints` filters strictly by `assigned_staff_id`.<br>- Non-assigned staff updating status receives `403 Forbidden`.<br>- Admin actions work across all stages with remark logging. | Fully functional. |
| **F10** | **Notification Dispatch & Idempotence**<br>- Created inside status transaction with `event_key`<br>- `UNIQUE` constraint on `event_key`<br>- Frontend replaces list, dedupes by ID, aborts on unmount, single toast<br>- Accurate unread counts | **EXISTS** | - Tested via `test_notifications.py` (4 tests PASSED) and `test_notifications_playwright.py` (1 PASSED).<br>- 6-stage lifecycle audit verified 0 duplicates in database.<br>- Toast alerts strictly on newer IDs. | Fully functional. |
| **F11** | **Admin Dashboard & Analytics**<br>- KPI cards and charts (status, category, location, monthly trend)<br>- Master complaints table with filters, search, pagination<br>- Categories CRUD<br>- People page (Approve/Reject, Deactivate, Delete)<br>- Export CSV matching dashboard totals | **PARTIAL** | - KPI metrics, charts (Recharts), filters, search, pagination, and category CRUD all work.<br>- People page handles pending staff approval/rejection.<br>- CSV export (`/api/admin/admin/export/csv`) streams accurate filtered records. | **Gap**: People page does not display quota limit badges (`Citizens: X/3`, `Staff: Y/5`, `Admins: Z/1`). |
| **F12** | **Security & Audits**<br>- bcrypt passwords<br>- JWT expiration & revocation<br>- RBAC (`role_required`)<br>- Citizen IDOR isolation<br>- Upload validation<br>- Rate limiting<br>- Bandit audit | **EXISTS** | - `bcrypt` with salt rounds = 12.<br>- JWT token revocation on `/api/auth/logout` via `revoked_tokens` table.<br>- Citizen IDOR isolation tested and passed.<br>- File uploads sanitized with UUID and extension check.<br>- Bandit scanned 2,251 LOC: 0 High severity, 10 Medium (dynamic SQL string concatenation for filters), 6 Low. | Medium Bandit findings should be refactored with strict parameter builders in Phase 2. |
| **F13** | **Reliability & Maintenance**<br>- Consistent JSON response format<br>- Backend logging to `backend/logs/`<br>- Friendly server-down error states<br>- Database backup script (`database/backup.bat`) | **PARTIAL** | - `api_response()` helper ensures consistent `{success, message, data, timestamp}` envelope across all endpoints.<br>- Frontend handles unreachable API with clear offline banners. | **Gap**: `backend/logs/` directory and rotating file logger not configured. `database/backup.bat` does not exist. |
| **F14** | **Responsive Design & Accessibility**<br>- Responsive at 360px, 768px, 1280px<br>- No horizontal scroll<br>- Form labels and ARIA attributes<br>- Keyboard navigation | **EXISTS** | - Verified with Playwright at 360x800 and 1920x1080 (`test_responsive_banner.py` PASSED).<br>- Role radiogroups support arrow key navigation and space/enter selection.<br>- Buttons have `aria-label` attributes (`#notifications-bell-btn`). | Fully functional. |
| **F15** | **Developer Experience & Hygiene**<br>- `requirements.txt` complete & pinned<br>- Zero Pylance import warnings<br>- Linter clean (`npm run lint`)<br>- Production build passes (`npm run build`)<br>- Vite `allowedHosts`<br>- No hardcoded localhost URLs<br>- `start_fixnear.bat` | **PARTIAL** | - `npm run lint` passes with 0 errors.<br>- `npm run build` passes in 9.04s.<br>- `.vscode/settings.json` configured with extraPaths and diagnostic overrides.<br>- Images served via relative `/api/uploads/...`.<br>- `start_fixnear.bat` exists. | **Gap**: `requirements.txt` is missing some testing/production packages (`waitress`, `reportlab`, `pillow`, `bandit`, `pip-audit`). `conftest.py` is missing in `backend/`. Vite config lacks `server.allowedHosts`. |

---

## 3. Bug Reproduction Log (B1 – B13)

| Bug ID | Description | Reproduced? | Root Cause / Diagnosis | Recommended Resolution (Phase 2) |
| :--- | :--- | :---: | :--- | :--- |
| **B1** | `frontend/index.html` opened directly shows "run npm run dev" placeholder or blank page | **YES** | Browsers block ES modules (`<script type="module">`) over the `file://` protocol due to CORS security policies. The root `<div>` remains blank with no helpful offline/preview guidance. | Add a fallback `<noscript>` and a subtle `<div id="file-protocol-warning">` informing users to serve via Vite dev server or run `npm run preview`. |
| **B2** | Login shows "Your session expired or was revoked" on fresh visit | **NO (RESOLVED)** | Previously, `api.js` Axios interceptor triggered `window.location.href = '/login?session_expired=true'` on any 401 response, including unauthenticated public checks. It was fixed to exclude `/login`, `/register`, `/tracker`, and public endpoints. Fresh visits to `/login` now show no warning. | Verified resolved; maintain regression tests. |
| **B3** | Role cards appear twice on login page; must be ONE selector above email | **NO (RESOLVED)** | Previously, both a role grid and extra cards were rendered. Refactored in `LoginPage.jsx` to render exactly one accessible 3-item role radiogroup directly above the email input. | Verified resolved; verified in UI tests. |
| **B4** | Staff login `vikram.roads@fixnear.gov.in` fails with "Invalid email or password" | **NO (RESOLVED)** | In `seed_demo_data.py`, all seeded accounts now use consistent bcrypt hashing (`Staff@123` -> `$2b$12$...`). Verified live: returns `200 OK` ("Welcome back, Vikram Verma!"). | Verified resolved across all 7 seeded accounts. |
| **B5** | Pylance import warnings (flask, jwt, dotenv, etc.) & unused hints in WebServer.java | **PARTIAL** | `.vscode/settings.json` was added with `python.analysis.extraPaths` and interpreter path. No `WebServer.java` file exists in the workspace. | Expand `requirements.txt` and add root `conftest.py` to ensure IDE auto-detects all virtual environment packages without overrides. |
| **B6** | No register option for staff and admin on login page | **YES** | In `LoginPage.jsx`, the registration link was entirely removed during a prior update. Users cannot navigate to register as Citizen, request a Staff account, or setup Admin. | Add a dynamic registration link below the form that follows the selected role: "New citizen? Register here", "Municipal technician? Request staff account", or "Administrator setup". |
| **B7** | Account data anomalies: 7 active citizens (limit 3), test accounts (IDs 9, 10, 12, 13), email typo `jyothi@gmai.com`, pending staff 12 | **YES** | Database contains 14 total user accounts: 7 active citizens (`Amit`, `Sneha`, `Vikram M`, `nikki`, `jyothi@gmai.com`, `Audit Citizen`, `Audit Citizen 2`), test accounts from previous runs, and a typo in user 8 (`jyothi@gmai.com`). | Run data cleanup migration: fix typo to `jyothi@gmail.com`, delete or deactivate audit test accounts (9, 10, 12, 13), and ensure exactly 3 active citizens remain to respect `MAX_CITIZENS = 3`. |
| **B8** | Public tracker stuck on "Tracking..." for `FN-2026-0005`; code format mismatch | **NO (RESOLVED)** | Code lookup was normalized on backend to accept `FN-2026-5`, `FN-2026-0005`, and `FN-2026-00005`. `PublicTrackerPage.jsx` has a 10s request timeout and `finally` reset for `loading`. All 5 tests in `test_public_tracker.py` pass. | Verified resolved. |
| **B9** | Footer "PROJECT INFORMATION" card, "Final-Year B.Tech..." chip, "Open Demo Portals" banner, and dead footer links | **YES (PARTIAL)** | Landing page banner was updated, but `Footer.jsx` still contains dead spans ("Civic Engagement", "Duplicate Detection Protocol", "Audit Trail Logged") and a hardcoded "Platform Specifications" / "Stack: React..." card. | Replace dead links with functional modals or clean academic links (Privacy Policy, Terms of Service, Civic Contact) and remove tech stack text from footer. |
| **B10** | Notifications appear multiple times (duplicate rows, polling, React StrictMode) | **NO (RESOLVED)** | Database migration added `event_key` with a `UNIQUE` index. Backend helper uses deterministic keys. Frontend `Navbar.jsx` replaces state, debounces polling, and toasts only newer IDs. Full lifecycle audit yielded 0 duplicates. | Verified resolved; 5 automated tests pass. |
| **B11** | Unregistered citizens cannot report issues or check if an issue already exists nearby | **YES** | Guest reporting (`POST /api/public/complaints`) and public issues feed (`/issues`) do not exist. Unauthenticated users are redirected to login. | Implement Feature F5 (Guest reporting) and Feature F6 (Public Reported Issues page with voting). |
| **B12** | Seed data must contain ~15 realistic complaints covering every status with history & notifications | **PARTIAL** | Database currently contains 23 complaints across all 7 statuses (Reported: 2, Verified: 4, Assigned: 4, In Progress: 5, Resolved: 2, Closed: 5, Rejected: 1). However, `seed.sql` has user ID mismatches (user 4 used as citizen instead of staff). | Clean `database/seed.sql` and `database/seed_demo_data.py` so exactly 15 clean, realistic complaints are seeded with accurate user role foreign keys and 0 duplicates. |
| **B13** | Console errors, failed requests, mobile overflow, Bandit findings | **YES (PARTIAL)** | - `npm run lint`: 0 errors.<br>- Mobile responsiveness at 360px: clean.<br>- Bandit reported 10 Medium findings for dynamic SQL string concatenation in filter queries. | Refactor dynamic SQL query assembly to eliminate Bandit warnings. Pin remaining packages in `requirements.txt`. |

---

## 4. Current Test Suite Status

```text
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-8.2.2, pluggy-1.7.0
rootdir: C:\Users\singa\FixNear
plugins: platformdirs-4.13.5, cov-7.1.0, playwright-0.10.0
collected 37 items

test_additional_features.py (6/6 tests passed)
test_fixnear.py (19/19 tests passed)
test_notifications.py (4/4 tests passed)
test_notifications_playwright.py (1/1 tests passed)
test_responsive_banner.py (1/1 tests passed)
test_tracker_playwright.py (1/1 tests passed)
test_public_tracker.py (5/5 tests passed)

======================== 37 passed in 86.41s (0:01:26) ========================
```

---

## 5. Next Steps for Phase 2 (Implementation Plan)

Upon your approval of this audit, Phase 2 will execute the following prioritized fixes:

1. **Critical Data Cleanup & Seeder Correction (B7, B12)**:
   - Deactivate/delete orphan test accounts (IDs 9, 10, 12, 13).
   - Fix email typo `jyothi@gmai.com` -> `jyothi@gmail.com`.
   - Ensure exactly 3 active citizens (`Amit Kumar`, `Sneha Reddy`, `Vikram Malhotra`) to strictly respect `MAX_CITIZENS = 3`.
   - Correct foreign keys in `database/seed.sql` and `database/seed_demo_data.py`.
2. **Registration Links & Role-Based Flow (B6, F2)**:
   - Add dynamic "Register as \<role\>" link in `LoginPage.jsx` following `selectedRole`.
   - Verify citizen, staff application, and admin setup flows.
3. **Guest Reporting & Public Issues Portal (B11, F5, F6)**:
   - Implement `POST /api/public/complaints` with rate limiting, honeypot, and tracking code generation.
   - Update `/report` to allow guest submission when not logged in.
   - Build `/issues` public feed with filters, keyword search, safe field projections, and "I have the same issue" voting.
4. **Public Tracker & Success Enhancements (F3, F4)**:
   - Add one-click **Copy button** for complaint code on the submission success screen.
   - Add rate-limited "Forgot my code?" phone lookup on `/tracker`.
5. **Footer & UI Polish (B9)**:
   - Remove tech stack text and dead links from `Footer.jsx`.
   - Add academic footer links (Privacy Policy, Terms of Use, Municipal Contact).
6. **Codebase Reliability & Security Hardening (B13, F12, F13, F15)**:
   - Refactor filter queries to address Bandit findings.
   - Configure backend logging to `backend/logs/app.log`.
   - Create `database/backup.bat` and root `conftest.py`.
   - Update `requirements.txt` with pinned dependencies.

