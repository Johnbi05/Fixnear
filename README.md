# FixNear — Local Problem Reporting and Complaint Tracking Platform

> **"Report Local Problems. Track Every Solution."**  
> *A Final-Year B.Tech Computer Science & Engineering Capstone Project*

---

## 1. Project Abstract

Urban local governance and municipal service delivery frequently suffer from a significant transparency and communication deficit. Citizens encountering road potholes, overflowing garbage dumps, broken streetlights, or drainage overflow lack an accessible, accountable digital mechanism to log grievances and monitor their resolution progress. Traditional helpline portals or physical complaint registers are opaque, fail to provide verifiable lifecycle updates, and lack automated checks against duplicate submissions.

**FixNear** is a full-stack, enterprise-grade civic technology web application designed to bridge this divide. It establishes a closed-loop, accountable ecosystem connecting three primary user tiers: **Citizens**, **Departmental Field Staff**, and **Municipal Administrators**. FixNear incorporates a 6-stage finite state machine (`Reported` $\rightarrow$ `Verified` $\rightarrow$ `Assigned` $\rightarrow$ `In Progress` $\rightarrow$ `Resolved` $\rightarrow$ `Closed`), an automated text-and-proximity duplicate detection algorithm, immutable relational audit logging, server-side JWT authentication with token revocation, bcrypt password hashing, and real-time operational analytics built with Recharts.

---

## 2. Technology Stack

| Layer | Technologies Used |
|---|---|
| **Frontend UI/UX** | **React.js 18**, **Vite**, React Router v6, Axios (with JWT interceptor), **Recharts** (operational analytics), **Lucide React** (modern iconography), custom responsive CSS3 design system with teal palette (`#0d9488`) |
| **Backend REST API** | **Python 3.12**, **Flask 3.0**, **Flask-JWT-Extended** (JWT authentication & server blocklisting), **Flask-CORS**, **bcrypt** (salted cryptographic password hashing), **python-dotenv** |
| **Database Tier** | **MySQL 8.0+** (primary relational engine with foreign keys, indexes, cascades) + Portable universal SQLite adapter for zero-dependency demos |
| **Development & Inspection**| Visual Studio Code, MySQL Workbench, Git, PyTest |

---

## 3. Demo User Accounts

All demo accounts are pre-seeded in `database/seed.sql` and `database/seed_demo_data.py`:

| Role | Name | Email Address | Password | Description / Department |
|---|---|---|---|---|
| **Administrator** | Super Admin | `admin@fixnear.gov.in` | `Admin@123` | City municipal administration, full oversight, verification & assignment |
| **Staff Technician** | Vikram Verma | `vikram.roads@fixnear.gov.in` | `Staff@123` | Road repairs & infrastructure maintenance technician |
| **Staff Technician** | Rajesh Sharma | `rajesh.sharma@fixnear.gov.in` | `Staff@123` | Field worker assigned to Water & Drainage tasks |
| **Staff Technician** | Priya Patel | `priya.patel@fixnear.gov.in` | `Staff@123` | Senior technician assigned to Sanitation & Garbage |
| **Citizen** | Amit Kumar | `amit.kumar@gmail.com` | `Citizen@123` | Resident submitting local civic issues |
| **Citizen** | Sneha Reddy | `sneha.reddy@gmail.com` | `Citizen@123` | Resident submitting local civic issues |
| **Citizen** | Vikram Malhotra | `vikram.m@gmail.com` | `Citizen@123` | Resident submitting local civic issues |

---

## 4. Role-Aware Registration & Security Gating

FixNear provides distinct registration workflows tailored to civic governance policies. Self-registration for Staff and Administrators is strictly gated to prevent unauthorized administrative escalation or unverified field workers:

| Role | Endpoint | Activation Status | Security Gating & Limits |
|---|---|---|---|
| **Citizen** | `POST /api/auth/register/citizen` | Immediate (`is_active=1`, `approval_status='approved'`) | Enforces `MAX_CITIZENS` cap (default: 3 active citizens). When the limit is reached, returns HTTP 409 (`Citizen registration is full (3/3)`). Logs user in immediately with JWT. |
| **Staff Technician** | `POST /api/auth/register/staff` | Pending Approval (`is_active=0`, `approval_status='pending'`) | Requires departmental assignment (`Roads & Streetlights`, `Sanitation & Garbage`, etc.). Staff cannot sign in until approved. Enforces `MAX_STAFF` (default: 5) on approved staff and `MAX_PENDING_STAFF` (default: 10) on pending requests. Administrators review and approve/reject staff requests in the Admin Console. |
| **Administrator** | `POST /api/auth/register/admin` | Immediate upon verification (`is_active=1`, `approval_status='approved'`) | Restricted by secret `ADMIN_SETUP_CODE` compared using timing-attack resistant `hmac.compare_digest`. Rate-limited to 5 attempts per 15 minutes per IP. Enforces `MAX_ADMINS` (default: 1). If an admin already exists, registration is blocked with HTTP 409 (`An administrator already exists. Contact the current admin.`). |

*Note: All limits and setup codes are demo-configurable in `backend/.env`.*

---

## 5. Environment Variables & Configuration

### Backend Configuration (`backend/.env`)

| Variable | Default Value | Description |
|---|---|---|
| `SECRET_KEY` | `fixnear-dev-secret-key-2026` | Flask session and cryptographic signing key |
| `JWT_SECRET_KEY` | `fixnear-jwt-secret-key-...` | Secret used to sign HMAC-SHA256 JWT tokens |
| `JWT_EXPIRY_HOURS` | `24` | Expiration window for access tokens |
| `DATABASE_TYPE` | `mysql` | Primary database engine (`mysql` or `sqlite`) |
| `MYSQL_HOST` / `PORT` | `127.0.0.1` / `3306` | MySQL connection host and port |
| `MYSQL_USER` / `PASSWORD` | `root` / `""` | MySQL user credentials |
| `MYSQL_DB` | `fixnear_db` | MySQL database name |
| `SQLITE_PATH` | `../database/fixnear.db` | Fallback SQLite database path |
| `ADMIN_SETUP_CODE` | `FIXNEAR-ADMIN-2026-SETUP` | Confidential authorization code required for admin registration |
| `MAX_CITIZENS` | `3` | Maximum active citizen accounts permitted |
| `MAX_STAFF` | `5` | Maximum active approved staff technicians permitted |
| `MAX_PENDING_STAFF` | `10` | Maximum pending + active staff registration requests |
| `MAX_ADMINS` | `1` | Maximum administrator accounts permitted |
| `CORS_ORIGINS` | `http://localhost:5173,...` | Allowed CORS origins for Vite client |

### Frontend Configuration (`frontend/.env`)

| Variable | Default Value | Description |
|---|---|---|
| `VITE_API_URL` | `http://127.0.0.1:5000/api` | Backend REST API base URL |
| `VITE_SHOW_DEMO` | `true` | Toggles the "Use demo <Role> account" link on the Login page |

---

## 6. Key Modules & Features

### 1. Citizen Portal
- **Self-Registration & Secure Login**: Email/password authentication; public registration is strictly constrained to the `citizen` role.
- **Geotagged Problem Submission**: Capture title, category, description, location, optional browser GPS coordinates, and evidence photo.
- **Duplicate Detection Warning**: Instant pre-check evaluates existing open complaints within the same area using Jaccard token similarity + SequenceMatcher + Haversine distance.
- **Personalized Complaint Tracking**: View submitted issues (`GET /api/complaints/my`), real-time stage stepper (`ComplaintTimeline`), and in-app status notifications.

### 2. Staff Field Operations Portal
- **Department-Specific Task Queue**: View grievances assigned to the logged-in technician by municipal administration (`GET /api/staff/complaints`).
- **Progress Tracking**: Transition work orders to `In Progress` and `Resolved` (`PUT /api/complaints/<id>/status`).
- **Resolution Proof Submission**: Attach photo evidence and descriptive repair notes upon completion.

### 3. Municipal Administrator Console
- **Operational KPIs & Analytics**: Live counters for unverified reports, active field assignments, resolution rates, and category distribution (`GET /api/analytics/summary`).
- **Interactive Recharts Visuals**: 7-day complaint ingestion trend, category breakdown, status distribution, and staff workload comparison.
- **Verification & Rejection Gate**: Formally verify valid complaints (`PUT /api/complaints/<id>/verify`) or reject out-of-scope issues with recorded reasons (`PUT /api/complaints/<id>/reject`).
- **Workforce Allocation**: Assign verified complaints to eligible staff technicians with target priority (`PUT /api/complaints/<id>/assign`).
- **Administrative Closure**: Review staff resolution evidence and formally close grievances (`PUT /api/complaints/<id>/close`).
- **User & Category Management**: Provision new staff accounts (`POST /api/staff`), manage users (`GET/PUT/DELETE /api/users`), and define new civic categories.
- **CSV Report Export**: Download filtered complaint datasets for governmental reporting.

### 4. Public Transparency & Quick Tracker
- **No-Login Public Tracker**: Any resident can input a complaint code (e.g., `FN-2026-00001`) to inspect its verified resolution journey.
- **Live Civic Pulse**: Public feed of recently resolved municipal issues.

---

## 5. Repository Structure

```text
FixNear/
├── frontend/                        # Vite + React.js Application
│   ├── src/
│   │   ├── assets/                  # Static assets & icons
│   │   ├── components/              # StatusBadge, DuplicateModal, Timeline, ProtectedRoute
│   │   ├── context/                 # AuthContext (JWT management & roles)
│   │   ├── layouts/                 # Navbar (with notifications dropdown), Footer
│   │   ├── pages/                   # Landing, Login, Register, Dashboards, Complaint Detail, 404
│   │   ├── services/                # Axios instance with JWT interceptor & dev proxy
│   │   ├── App.jsx                  # Main application routing
│   │   ├── main.jsx                 # React root entry point
│   │   └── index.css                # Professional CSS design system
│   ├── package.json                 # Frontend dependencies (React Router, Axios, Recharts, Lucide)
│   ├── vite.config.js               # Dev proxy: /api -> http://localhost:5000
│   ├── .env.example                 # Frontend environment variables
│   └── index.html                   # HTML entry point (<div id="root">)
├── backend/                         # Flask REST API
│   ├── app/
│   │   ├── middleware/
│   │   │   └── auth.py              # JWT verification & @role_required decorator
│   │   ├── models/
│   │   │   └── db.py                # Database connection & query engine (MySQL + SQLite fallback)
│   │   ├── routes/
│   │   │   ├── auth_routes.py       # Register, login, me, profile, logout
│   │   │   ├── complaint_routes.py  # Complaint submission, my complaints, verify, assign, status
│   │   │   ├── staff_routes.py      # Staff assigned tasks
│   │   │   ├── admin_routes.py      # User management, staff creation, analytics summary, CSV export
│   │   │   ├── notification_routes.py # In-app notification endpoints
│   │   │   └── upload_routes.py     # Secure evidence image delivery
│   │   ├── services/
│   │   │   ├── duplicate_detector.py # Hybrid text Jaccard + Levenshtein + geospatial distance
│   │   │   └── notification_service.py # Lifecycle notification dispatcher
│   │   ├── utils/
│   │   │   ├── helpers.py           # Unique code generator (FN-YYYY-XXXXX) & standardized API responses
│   │   │   └── security.py          # bcrypt password hashing & secure file upload handling
│   │   └── __init__.py              # Flask application factory
│   ├── tests/
│   │   ├── test_fixnear.py          # Core auth, RBAC & workflow tests
│   │   └── test_additional_features.py # Analytics summary, CSV export, and security tests
│   ├── uploads/                     # Upload storage (complaints & resolutions)
│   ├── app.py                       # Primary Flask server entry point
│   ├── run.py                       # Alternative runner
│   ├── config.py                    # Environment configuration
│   ├── requirements.txt             # Backend dependencies (Flask, PyMySQL, bcrypt, pytest)
│   └── .env.example                 # Backend environment variables
├── database/
│   ├── schema.sql                   # MySQL 8.0+ DDL schema (users, categories, complaints, history, notifications)
│   ├── seed.sql                     # SQL seed script with 6 categories, demo users, 20 sample complaints
│   ├── seed_demo_data.py            # Python seeder script (works with MySQL and SQLite)
│   └── fixnear.db                   # Pre-seeded SQLite database for zero-configuration startup
├── docs/
│   ├── api-documentation.md         # Comprehensive REST API specifications
│   ├── architecture.md              # System architecture, RBAC design & state machine
│   ├── er-diagram.md                # Entity-Relationship diagram in Mermaid
│   └── test-report.md               # Automated PyTest execution report (16/16 passed)
├── start_fixnear.bat                # Windows One-Click Server Launcher
├── README.md                        # Project documentation
└── .gitignore                       # Clean version control exclusions
```

---

## 6. Setup and Installation Guide (Windows)

### Prerequisites:
- **Python 3.10+** (Python 3.12 recommended)
- **Node.js 18+** & npm
- *(Optional)* **MySQL Server 8.0+** & MySQL Workbench (FixNear runs out-of-the-box with SQLite if MySQL is not installed).

---

### Option A: One-Click Launch (Easiest)

Simply double-click `start_fixnear.bat` from `D:\FixNear\`.  
It will automatically:
1. Start the Flask Backend on `http://127.0.0.1:5000`
2. Start the Vite React Frontend on `http://localhost:5173`
3. Launch your browser directly to `http://localhost:5173`

---

### Option B: Manual Setup Step-by-Step

#### Step 1: Database Setup (MySQL)
If you are using MySQL:
1. Open **MySQL Workbench** and connect to your local MySQL server.
2. Open `database/schema.sql` and execute it to create the database and tables:
   ```sql
   SOURCE D:/FixNear/database/schema.sql;
   ```
3. Open `database/seed.sql` and execute it to populate demo data:
   ```sql
   SOURCE D:/FixNear/database/seed.sql;
   ```

*Note: If MySQL is not running, the application automatically falls back to the embedded SQLite database `database/fixnear.db` with zero configuration!*

#### Step 2: Backend Setup
1. Open a terminal in `D:\FixNear\backend`:
   ```powershell
   cd D:\FixNear\backend
   ```
2. Activate the pre-created virtual environment (or create one):
   ```powershell
   .\venv\Scripts\Activate.ps1
   # Or create new: python -m venv venv && .\venv\Scripts\Activate.ps1
   ```
3. Install backend dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
4. Start the Flask Backend server:
   ```powershell
   python app.py
   ```
   *The backend will start at `http://127.0.0.1:5000`.*

#### Step 3: Frontend Setup
1. Open a separate terminal in `D:\FixNear\frontend`:
   ```powershell
   cd D:\FixNear\frontend
   ```
2. Start the Vite React development server:
   ```powershell
   npm.cmd run dev
   ```
3. Open your browser and navigate to:
   ```
   http://localhost:5173
   ```

---

## 9. Running Backend Automated Tests

FixNear includes an automated test suite covering authentication, RBAC authorization, duplicate detection, registration caps, approval workflows, and lifecycle status transitions:

```powershell
cd D:\FixNear\backend
.\venv\Scripts\pytest.exe tests -v
```

**Results**: 25 passed in ~24.8 seconds (100% pass rate).

---

## 8. Academic Viva & Project Defense Guide

When demonstrating this project to examiners and evaluators, emphasize these key architectural highlights:

1. **Not a Dummy Mockup**: Every button, form submission, status update, and notification triggers real backend REST calls and modifies relational database state.
2. **Strict Role-Based Security**: 
   - A Citizen cannot change their role to Admin during registration.
   - A Citizen cannot query or view another citizen's complaints (`GET /api/complaints/<id>` enforces strict database-level ownership check).
   - Staff technicians can only view complaints assigned to their employee ID.
3. **Finite State Machine Enforcement**:
   - Complaints follow a strict transition chain: `Reported` $\rightarrow$ `Verified` $\rightarrow$ `Assigned` $\rightarrow$ `In Progress` $\rightarrow$ `Resolved` $\rightarrow$ `Closed`.
   - Bypassing transitions (e.g. attempting to close an unverified issue) is rejected by the backend with HTTP 400.
4. **Duplicate Prevention Algorithm**:
   - Compares civic category, textual token overlap (Jaccard similarity + SequenceMatcher), and geographic distance (Haversine formula on latitude/longitude).
5. **Session Invalidation**:
   - Logout immediately revokes the JWT token by storing its unique identifier (`jti`) in a server-side `revoked_tokens` table.
