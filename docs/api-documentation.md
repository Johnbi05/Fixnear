# FixNear — REST API Specification

**Base URL**: `http://127.0.0.1:5000/api` (dev proxy `/api`)  
**Authentication**: Bearer Token via HTTP Header `Authorization: Bearer <JWT_ACCESS_TOKEN>`  
**Standard Response Format**:
```json
{
  "success": true,
  "message": "Descriptive response message",
  "data": {},
  "timestamp": "2026-10-26T15:30:00Z"
}
```

---

## 1. Authentication Endpoints (`/api/auth`)

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `POST` | `/api/auth/register/citizen` | Public | Register new Citizen account (enforces `MAX_CITIZENS`, returns JWT) |
| `POST` | `/api/auth/register/staff` | Public | Submit Staff technician application (`approval_status='pending'`, requires department) |
| `POST` | `/api/auth/register/admin` | Restricted | Register Administrator (`ADMIN_SETUP_CODE` required, rate-limited, enforces `MAX_ADMINS`) |
| `POST` | `/api/auth/register` | Public | Backward-compatible alias for Citizen registration |
| `POST` | `/api/auth/login` | Public | Authenticate user & return JWT (enforces approval & active status) |
| `GET` | `/api/auth/me` | Authenticated | Get current user profile |
| `GET` | `/api/auth/profile` | Authenticated | Alias for profile lookup |
| `PUT` | `/api/auth/profile` | Authenticated | Update name, phone, password |
| `POST` | `/api/auth/logout` | Authenticated | Revoke JWT via server blocklist |

---

## 2. Complaint Endpoints (`/api/complaints`)

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `GET` | `/api/complaints/categories` | Public | List active civic categories |
| `GET` | `/api/complaints/public/stats` | Public | Landing page counters |
| `GET` | `/api/complaints/public/recent` | Public | Recently resolved issues |
| `POST` | `/api/complaints/check-duplicate` | Authenticated | Text + geo duplicate evaluation |
| `POST` | `/api/complaints` | Citizen | Submit new complaint with optional photo |
| `GET` | `/api/complaints/my` | Citizen | Retrieve citizen's own complaints |
| `GET` | `/api/complaints` | Role-Aware | List complaints (Citizen=own, Staff=assigned, Admin=all) |
| `GET` | `/api/complaints/<id>` | Role-Aware | Full details & status history audit trail |

---

## 3. Workflow & Status Transitions

| Method | Endpoint | Access | Allowed Transitions |
|---|---|---|---|
| `PUT` | `/api/complaints/<id>/verify` | Admin | `Reported` -> `Verified` |
| `PUT` | `/api/complaints/<id>/reject` | Admin | `Reported` -> `Rejected` (with reason) |
| `PUT` | `/api/complaints/<id>/assign` | Admin | `Verified`/`Reported` -> `Assigned` (assign staff & priority) |
| `PUT` | `/api/complaints/<id>/status` | Staff/Admin | `Assigned` -> `In Progress` -> `Resolved` (with notes) |
| `PUT` | `/api/complaints/<id>/close` | Admin | `Resolved` -> `Closed` (final municipal sign-off) |

---

## 4. Staff Endpoints (`/api/staff`)

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `GET` | `/api/staff/complaints` | Staff | List tasks assigned to logged-in staff |

---

## 5. Admin Management Endpoints

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `GET` | `/api/users` / `/api/admin/users` | Admin | List users filtered by role, approval status, and search |
| `GET` | `/api/admin/staff/pending` | Admin | List pending staff technician registration requests |
| `PUT` | `/api/admin/staff/<id>/approve` | Admin | Approve pending staff (enforces `MAX_STAFF`, activates account) |
| `PUT` | `/api/admin/staff/<id>/reject` | Admin | Reject pending staff request (notifies applicant) |
| `POST` | `/api/staff` | Admin | Directly provision new staff account |
| `PUT` | `/api/admin/users/<id>/toggle-active` | Admin | Toggle account active/inactive state |
| `GET` | `/api/analytics/summary` | Admin | Aggregate counts by status, category, priority, and 7-day trend |
| `GET` | `/api/admin/export/csv` | Admin | Export filtered complaint database to CSV |
| `PUT` | `/api/users/<id>` | Admin | Update user details or role |
| `DELETE` | `/api/users/<id>` | Admin | Deactivate user account |
| `GET` | `/api/analytics/summary` | Admin | Counts by status, category, trend, avg resolution time |
| `GET` | `/api/admin/dashboard` | Admin | High-level system KPI counters |
| `GET` | `/api/admin/categories` | Admin | List all categories with counts |
| `POST` | `/api/admin/categories` | Admin | Add new civic category |
| `PUT` | `/api/admin/categories/<id>`| Admin | Update category details |
| `GET` | `/api/admin/export/csv` | Admin | Authorized CSV report export |

---

## 6. Notifications Endpoints (`/api/notifications`)

| Method | Endpoint | Access | Description |
|---|---|---|---|
| `GET` | `/api/notifications` | Authenticated | List user notifications & unread count |
| `PUT` | `/api/notifications/<id>/read` | Authenticated | Mark specific notification as read |
| `PUT` | `/api/notifications/read-all` | Authenticated | Mark all notifications as read |
