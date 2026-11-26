# FixNear — Comprehensive Bug & Defect Audit Log

**Project**: FixNear — Local Problem Reporting and Complaint Tracking Platform  
**Document Reference**: `docs/testing/bug_log.md`  
**Audit Stage**: Phase 1 Complete (Independent QA Audit — No code changed yet)  

---

## 1. Defect Summary by Severity

| Severity Level | Open Bugs | Root Cause Summary | Impact |
| :--- | :---: | :--- | :--- |
| **Critical** | `0` | None detected. Core database integrity and parameterization verified. | No catastrophic crashes. |
| **High** | `4` | MySQL timeout latency, registration check ordering, admin route mapping, seeder unpack crash. | Affects performance, capacity error clarity, and seeding tool. |
| **Medium** | `2` | Disallowed upload message inconsistency, duplicate detector similarity threshold tuning. | Edge-case validation and heuristic tuning. |
| **Low** | `1` | Transitive dependency package advisories flagged by audit tools. | Maintenance and patch updates. |
| **TOTAL** | **7** | **Ready for review before proceeding to Phase 3 Fixes.** | — |

---

## 2. Detailed Bug Log Table

| Bug ID | Module | Description | Steps to Reproduce | Expected vs Actual | Severity | Root Cause | Status |
| :--- | :--- | :--- | :--- | :--- | :---: | :--- | :---: |
| **BUG-01** | `Database/Config` | **2000ms+ MySQL Connection Timeout on Every API Request** | Execute any API call when local MySQL 3306 service is offline. | **Expected**: Fast fallback (< 50ms) to SQLite when MySQL is unreachable.<br>**Actual**: Every request attempts TCP connect to `127.0.0.1:3306`, blocking for ~2000ms before falling back to SQLite, causing API latency to average 2078ms. | **High** | `db.py` attempts `pymysql.connect` on each context without checking or caching connection failure state, or `DATABASE_TYPE` is not defaulted to `sqlite` when MySQL is absent. | **Open** |
| **BUG-02** | `Auth/Register` | **Duplicate Email Check Runs AFTER Capacity Limit Check** | Attempt to register with an existing citizen email (e.g. `AMIT.KUMAR@GMAIL.COM`) when citizen count is at cap (`MAX_CITIZENS=3`). | **Expected**: HTTP 409 "Email already registered."<br>**Actual**: HTTP 409 "Citizen registration is full (7/3)" because count check precedes existence check. | **High** | `auth_routes.py` line 120 checks `citizen_count >= max_citizens` before checking `query_db("SELECT id FROM users WHERE LOWER(TRIM(email)) = %s")`. | **Open** |
| **BUG-03** | `Admin Routes` | **Admin Route Blueprint Mapping Mismatch for Analytics and CSV Export** | Request `GET /api/admin/analytics/summary` or `GET /api/admin/reports/export-csv`. | **Expected**: Clean `/api/admin/...` endpoints for admin analytics and report export.<br>**Actual**: Endpoints returned HTTP 404 because they were registered under `/api/analytics/summary` and `/api/admin/export/csv`. | **High** | Inconsistent route decorators and alias definitions in `backend/app/routes/admin_routes.py`. | **Open** |
| **BUG-04** | `Database Seeder` | **`seed_demo_data.py` Crashes with `ValueError: too many values to unpack`** | Run `python database/seed_demo_data.py`. | **Expected**: Successful idempotent database provisioning.<br>**Actual**: Script crashes on line 355 with `ValueError: too many values to unpack (expected 5, got 6)`. | **High** | `users_data` tuples were updated to include `department` as the 6th element, but the summary printing loop unpacked only 5 items. | **Open** |
| **BUG-05** | `Complaints/Upload` | **Disallowed File Upload Message Inconsistency** | POST a complaint multipart form with an executable file (`.exe` or `.sh`). | **Expected**: Clear message indicating disallowed file format.<br>**Actual**: Returns generic `"Validation failed: Invalid file format."` without highlighting allowed extensions (`.jpg`, `.png`, `.webp`). | **Medium** | Error message formatting in upload validation logic in `complaint_routes.py`. | **Open** |
| **BUG-06** | `Duplicate Detection` | **Overly Broad Heuristic Matches Distinct Complaints in Same Category** | POST `/api/complaints/check-duplicate` with a distinct issue in an existing category. | **Expected**: Empty match list for complaints with distinct keywords.<br>**Actual**: Returns matches based primarily on category ID before textual cosine similarity is evaluated. | **Medium** | `duplicate_detector.py` candidate generation returns items without enforcing a strict minimum TF-IDF cosine threshold. | **Open** |
| **BUG-07** | `Dependencies` | **Upstream Advisory Security Patches Available in Dependencies** | Run `pip-audit` and `npm audit`. | **Expected**: Clean audit reports with all dependencies on latest patched versions.<br>**Actual**: 43 advisories in transitive packages (`Werkzeug`, `requests`, `python-dotenv`) and 4 npm advisories. | **Low** | Pinned dependency versions in `backend/requirements.txt` and `frontend/package.json`. | **Open** |

