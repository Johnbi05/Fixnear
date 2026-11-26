# FixNear — Comprehensive Test Plan & Quality Assurance Strategy

**Project**: FixNear — Local Problem Reporting and Complaint Tracking Platform  
**Target Architecture**: React (Vite) + Flask + MySQL/SQLite + JWT RBAC  
**Document Reference**: `docs/testing/test_plan.md`  
**Execution Mode**: Phase 1 — Comprehensive Audit & Non-Destructive Testing  

---

## 1. Executive Summary & Purpose

This test plan defines the formal quality assurance methodology, test cases, automated suites, security scans, and non-functional verifications for the FixNear civic complaint tracking platform. The objective is to independently audit the system against the project abstract, verify end-to-end functionality across all user roles (Citizen, Staff, Administrator, Guest), discover and document all defects, and ensure production readiness.

---

## 2. Test Scope & Module Breakdown

| Module ID | Module Name | Scope & Capabilities |
| :--- | :--- | :--- |
| **A. AUTH** | Authentication & Session | Login for citizen/staff/admin, credential verification, bcrypt validation, role mismatch rejection (403), deactivated accounts, pending/rejected staff checks, JWT lifecycle, token revocation blocklist, clean first-visit experience. |
| **B. REG** | Role-Aware Registration | Citizen immediate registration, citizen capacity limit (`MAX_CITIZENS=3`), staff registration with department, pending approval state (`approval_status='pending'`), staff cap (`MAX_STAFF=5`), admin registration with secret setup code (`ADMIN_SETUP_CODE`), admin single-instance limit (`MAX_ADMINS=1`), case-insensitive unique email enforcement, password strength requirements, endpoint-enforced role assignment. |
| **C. UI** | Login / Register Interface | Single "Sign in as" role selector above email, absence of duplicate role cards, "Use demo <Role> account" autofill helper, dynamic role-following register links, query-string preselection on register page. |
| **D. CIT** | Citizen Complaint Portal | Complaint submission with image upload, location coordinates and text, human-readable complaint code generation (`FN-YYYY-XXXXX`), required-field validation, personal complaint directory, status audit timeline, unread notifications bell. |
| **E. DUP** | Duplicate Detection | Pre-submission similarity detection (TF-IDF & category/location overlap), "possible duplicate" warning dialog, "Submit anyway" override, zero false positives on distinct civic issues. |
| **F. ADM** | Administrator Command Center | Real-time analytics KPI cards and Recharts visualizations, complaint triage, verification, rejection, duplicate linking, staff assignment, closure, multidimensional search and filters, category CRUD, people management, CSV data export. |
| **G. STF** | Staff Field Technician Portal | Strict assignment isolation (staff sees only their own assigned cases), status progression (In Progress, Resolved), mandatory resolution notes and remarks, protection against cross-staff modifications. |
| **H. SM** | State Machine & Audit History | Valid state transitions (`Reported -> Verified -> Assigned -> In Progress -> Resolved -> Closed`), invalid transition rejection (e.g. `Reported -> Resolved`), terminal state immutability, immutable audit history in `complaint_status_history`. |
| **I. SEC** | Security & Hardening | SQL injection resistance via parameterized queries, XSS input handling and escaping, IDOR horizontal privilege isolation, vertical RBAC privilege escalation prevention, expired/missing token rejections, upload validation (disallowed types, size limit, path traversal), CORS headers, rate limiting, zero password hash leaks in responses, static code scanning (Bandit, pip-audit, npm audit). |
| **J. NF** | Non-Functional Quality | Multi-device responsiveness (360px mobile, 768px tablet, 1280px desktop), keyboard accessibility, error handling for backend outages, structured server logging, API latency benchmarking. |
| **K. CH** | Code Health & Cleanliness | Zero Pylance unresolved import warnings, ESLint conformance, absence of stray non-project source files. |

---

## 3. Test Methodology & Automation Strategy

1. **Automated Backend Test Suite (`pytest`)**:
   - Comprehensive unit and integration test suite located at `backend/tests/test_fixnear.py` and `backend/tests/test_additional_features.py`.
   - Coverage metrics calculated with `pytest-cov`.
2. **Automated API & End-to-End Functional Test Suite (`test_suite_runner.py`)**:
   - Automated script executing HTTP API flows for all functional categories against live server on port 5000.
3. **Static Application Security Testing (SAST)**:
   - `bandit -r backend/ -f txt` to identify security vulnerabilities, hardcoded passwords, or insecure functions.
   - `pip-audit` to detect known CVEs in Python dependencies.
   - `npm audit` to detect known CVEs in Node.js dependencies.
4. **UI & Code Diagnostics**:
   - Playwright/Node browser inspection at 1920x1080 and 360x800 viewports.
   - Python AST and linter diagnostics across all workspace files.

---

## 4. Defect Severity Classification

- **Critical**: System crash, data loss, authentication bypass, unhandled fatal exception in core user journey, or major security vulnerability.
- **High**: Broken primary feature (e.g., complaint submission fails, role permission misconfiguration, limit enforcement failure).
- **Medium**: Secondary workflow defect, incorrect error message, UI rendering inconsistency, or seeder script issue.
- **Low**: Minor cosmetic defect, non-blocking typo, or documentation discrepancy.

