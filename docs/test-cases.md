# FixNear — Comprehensive Test Plan & Verification Matrix

**Project**: FixNear — Local Problem Reporting & Complaint Tracking Platform  
**Test Suite Type**: Automated PyTest + Integration + RBAC Security Validation  
**Execution Environment**: Python 3.12, Flask 3.0, PyMySQL / SQLite Engine, React 18 / Vite  
**Test Results**: **15 / 15 Passed (100% Success)**

---

## 1. Test Verification Matrix

| Test ID | Module | Test Scenario | Input Data | Expected Result | Actual Result | Status |
|---|---|---|---|---|---|:---:|
| **TC-AUTH-01** | Authentication | Citizen self-registration | Valid name, unique email, phone, password | 201 Created, JWT token generated with `role='citizen'` | 201 Created, token returned | **PASS** |
| **TC-AUTH-02** | Security | Prevent role escalation during public signup | Request payload with `role='admin'` | Request succeeds as citizen; role field ignored | User assigned `role='citizen'` | **PASS** |
| **TC-AUTH-03** | Authentication | Duplicate email registration rejection | Email already existing in database | 409 Conflict, descriptive error message | 409 Conflict returned | **PASS** |
| **TC-AUTH-04** | Security | Invalid credential authentication rejection | Registered email with wrong password | 401 Unauthorized, generic error message | 401 Unauthorized | **PASS** |
| **TC-AUTH-05** | Security | Server-side JWT revocation on logout | Valid active JWT token sent to `/auth/logout` | Token added to `revoked_tokens` table; future calls rejected with 401 | 401 on subsequent requests | **PASS** |
| **TC-COMP-01** | Complaint | Complaint submission & human-readable ID | Valid title, category, description, address | 201 Created, generates unique code `FN-YYYY-XXXX` | 201 Created (`FN-2026-0001`) | **PASS** |
| **TC-COMP-02** | Privacy / RBAC | Citizen Account Isolation | Citizen B requests Citizen A's private complaint ID | 403 Forbidden; complaint hidden from Citizen B's list | 403 Forbidden; 0 items in list | **PASS** |
| **TC-DUP-01** | Duplicate Engine | Pre-submission duplicate candidate detection | Similar title, description, and Indiranagar address | Identifies candidate with similarity score $\ge 55\%$ | Detected 78.5% match | **PASS** |
| **TC-WORK-01** | Workflow FSM | Full Lifecycle State Transition | Reported $\rightarrow$ Verified $\rightarrow$ Assigned $\rightarrow$ In Progress $\rightarrow$ Resolved $\rightarrow$ Closed | All 6 transitions succeed; audit trail records 6 entries | Status: Closed, 6 audit logs | **PASS** |
| **TC-WORK-02** | Workflow FSM | Prevent invalid transition skipping | Attempt to close complaint directly from Reported state | 400 Bad Request; must be in Resolved state | 400 Bad Request returned | **PASS** |
| **TC-ADMIN-01**| Analytics | Admin operational indicators & chart data | Valid admin JWT token to `/api/admin/analytics` | 200 OK, category breakdown, 7-day trend, staff load | 200 OK with formatted JSON | **PASS** |
| **TC-ADMIN-02**| Reporting | Authorized municipal CSV report export | Valid admin token to `/api/admin/export/csv` | 200 OK, `text/csv` stream with header row | `text/csv` with column headers | **PASS** |
| **TC-RBAC-01** | RBAC | Citizen barred from administrative console | Citizen JWT token sent to `/api/admin/analytics` | 403 Forbidden; role unauthorized | 403 Forbidden | **PASS** |
| **TC-NOTIF-01**| Notifications | In-app notification creation & mark as read | Transition triggers notification; mark read API | Unread count decreases from 1 to 0 | Unread count updated to 0 | **PASS** |
| **TC-SEC-01**  | File Security | Reject disallowed file upload extensions | File with `.sh` or `.exe` extension | 400 Bad Request, "Invalid file format" | 400 Bad Request rejected | **PASS** |

---

## 2. Test Execution Output Log

```text
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-8.2.2, pluggy-1.7.0 -- D:\FixNear\backend\venv\Scripts\python.exe
rootdir: D:\FixNear
collected 15 items

test_additional_features.py::test_admin_analytics_endpoint PASSED        [  6%]
test_additional_features.py::test_admin_csv_export PASSED                [ 13%]
test_additional_features.py::test_citizen_cannot_access_admin_endpoints PASSED [ 20%]
test_additional_features.py::test_notification_workflow_and_mark_read PASSED [ 26%]
test_additional_features.py::test_file_upload_rejects_disallowed_extension PASSED [ 33%]
test_additional_features.py::test_invalid_state_transition_prevented PASSED [ 40%]
test_fixnear.py::test_citizen_registration_success PASSED                [ 46%]
test_fixnear.py::test_public_registration_cannot_spoof_admin_or_staff PASSED [ 53%]
test_fixnear.py::test_duplicate_email_registration_rejected PASSED       [ 60%]
test_fixnear.py::test_invalid_login_credentials PASSED                   [ 66%]
test_fixnear.py::test_token_revocation_on_logout PASSED                  [ 73%]
test_fixnear.py::test_complaint_submission_and_human_readable_code PASSED [ 80%]
test_fixnear.py::test_citizen_account_isolation PASSED                   [ 86%]
test_fixnear.py::test_duplicate_detection_warns_on_similar_complaint PASSED [ 93%]
test_fixnear.py::test_full_complaint_lifecycle PASSED                    [100%]

======================= 15 passed in 5.27s =======================
```

