# FixNear — Automated Test Execution Report

**Date**: October 26, 2026  
**Test Framework**: Pytest 8.2.2  
**Test Target**: Flask REST API, Authentication, RBAC, Status Workflow, Duplicate Detection  
**Result**: 16/16 PASSED (100% Pass Rate)  
**Execution Time**: 5.96 seconds  

---

## Summary Table

| Test Identifier | Category | Status | Details |
|---|---|---|---|
| `test_citizen_registration_success` | Auth | PASSED | Valid citizen registration returns JWT & citizen role |
| `test_public_registration_cannot_spoof_admin_or_staff` | Security | PASSED | Privilege escalation blocked; role forced to citizen |
| `test_duplicate_email_registration_rejected` | Auth | PASSED | Unique email constraint enforced (409 Conflict) |
| `test_invalid_login_credentials` | Auth | PASSED | Invalid password rejected (401 Unauthorized) |
| `test_auth_me_endpoint` | Auth | PASSED | Profile retrieval with valid Bearer token |
| `test_token_revocation_on_logout` | Security | PASSED | Logout revokes token in blocklist immediately |
| `test_complaint_submission_and_human_readable_code` | Complaints | PASSED | Unique FN-YYYY-XXXXX sequence generation |
| `test_citizen_account_isolation` | Security / Privacy | PASSED | Citizen B cannot view or list Citizen A's complaints (403 Forbidden) |
| `test_duplicate_detection_warns_on_similar_complaint` | Logic | PASSED | Difflib + proximity algorithm detects duplicate candidates |
| `test_full_complaint_lifecycle` | Workflow | PASSED | Complete progression: Reported -> Verified -> Assigned -> In Progress -> Resolved -> Closed |
| `test_admin_analytics_summary_endpoint` | Admin / BI | PASSED | Counts by status, category, trend, avg resolution time |
| `test_admin_csv_export` | Admin / BI | PASSED | Authorized CSV export generation |
| `test_citizen_cannot_access_admin_endpoints` | Security / RBAC | PASSED | Role-based decorator forbids citizen from admin endpoints (403) |
| `test_admin_create_staff_and_manage_users` | Admin / RBAC | PASSED | Admin creates staff, lists users, and deactivates accounts |
| `test_notification_workflow_and_mark_read` | Notifications | PASSED | Notifications generated on status change and marked as read |
| `test_file_upload_rejects_disallowed_extension` | Security | PASSED | Malicious shell/exe script uploads rejected with 400 |

---

## Frontend Build Verification

```
vite v5.4.21 building for production...
transforming...
✓ 2380 modules transformed.
rendering chunks...
dist/index.html                   0.82 kB │ gzip:   0.47 kB
dist/assets/index-Bk__Bej0.css    4.04 kB │ gzip:   1.47 kB
dist/assets/index-D-Sumq_o.js   776.56 kB │ gzip: 213.91 kB
✓ built in 6.03s (0 errors)
```

