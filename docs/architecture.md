# FixNear — System Architecture & Technical Design Document

**FixNear — A Local Problem Reporting and Complaint Tracking Platform**  
*Final-Year Computer Science and Engineering Capstone Project*

---

## 1. System Overview & Architectural Paradigm

FixNear is engineered as a three-tier decoupled client-server civic technology web application:

```mermaid
flowchart TD
    subgraph ClientLayer ["1. Presentation Layer (Vite + React.js SPA)"]
        UI_Citizen["Citizen Dashboard & Reporting Form"]
        UI_Staff["Staff Field Operations Portal"]
        UI_Admin["Municipal Admin Console & Analytics"]
        UI_Public["Public Tracking & Transparency Feed"]
        AxiosClient["Axios Client (JWT Bearer Interceptors)"]
    end

    subgraph ApiGateway ["2. Application Layer (Python Flask REST API)"]
        Router["URL Routing & Blueprint Dispatcher"]
        AuthMiddleware["JWT RBAC Middleware & Token Blacklist"]
        DupEngine["Duplicate Detection Engine (Jaccard + Levenshtein)"]
        FileHandler["Secure Upload Handler & MIME Guard"]
        BusinessServices["Workflow State Machine & History Service"]
        NotifService["In-App Notification Dispatcher"]
    end

    subgraph DataLayer ["3. Data Persistence Layer (MySQL 8.0 / Universal Engine)"]
        UsersTbl[("users Table")]
        ComplaintsTbl[("complaints Table")]
        CategoriesTbl[("complaint_categories Table")]
        HistoryTbl[("complaint_history Table")]
        NotifTbl[("notifications Table")]
        RevokedTbl[("revoked_tokens Blocklist")]
    end

    UI_Citizen --> AxiosClient
    UI_Staff --> AxiosClient
    UI_Admin --> AxiosClient
    UI_Public --> AxiosClient

    AxiosClient -->|"HTTP/HTTPS REST JSON"| Router

    Router --> AuthMiddleware
    AuthMiddleware --> BusinessServices
    BusinessServices --> DupEngine
    BusinessServices --> FileHandler
    BusinessServices --> NotifService

    BusinessServices -->|"Parameterized SQL"| ComplaintsTbl
    BusinessServices --> UsersTbl
    BusinessServices --> CategoriesTbl
    BusinessServices --> HistoryTbl
    BusinessServices --> NotifTbl
    AuthMiddleware --> RevokedTbl
```

---

## 2. Relational Database Design (Entity Relationship Diagram)

```mermaid
erDiagram
    USERS ||--o{ COMPLAINTS : "submits (as citizen)"
    USERS ||--o{ COMPLAINTS : "assigned to (as staff)"
    USERS ||--o{ COMPLAINT_HISTORY : "initiates transition"
    USERS ||--o{ NOTIFICATIONS : "receives"
    COMPLAINT_CATEGORIES ||--o{ COMPLAINTS : "categorizes"
    COMPLAINTS ||--o{ COMPLAINT_HISTORY : "tracks audit trail"
    COMPLAINTS ||--o{ NOTIFICATIONS : "triggers alerts"
    COMPLAINTS ||--o{ COMPLAINTS : "links duplicate report"

    USERS {
        int id PK
        string email UK
        string password_hash
        string full_name
        string phone
        enum role "citizen, staff, admin"
        string department
        boolean is_active
        datetime created_at
    }

    COMPLAINT_CATEGORIES {
        int id PK
        string name UK
        string description
        enum default_priority "low, medium, high, urgent"
        boolean is_active
        datetime created_at
    }

    COMPLAINTS {
        int id PK
        string complaint_code UK "FN-YYYY-XXXX"
        int citizen_id FK
        int category_id FK
        string title
        text description
        string address
        decimal latitude
        decimal longitude
        string image_path
        enum status "Reported, Verified, Assigned, In Progress, Resolved, Closed, Rejected"
        enum priority "low, medium, high, urgent"
        int assigned_staff_id FK
        datetime assigned_at
        datetime resolved_at
        datetime closed_at
        text resolution_remarks
        string resolution_image_path
        text rejection_reason
        boolean is_potential_duplicate
        int duplicate_of_id FK
        datetime created_at
        datetime updated_at
    }

    COMPLAINT_HISTORY {
        int id PK
        int complaint_id FK
        string from_status
        string to_status
        int changed_by_user_id FK
        text remarks
        datetime created_at
    }

    NOTIFICATIONS {
        int id PK
        int user_id FK
        int complaint_id FK
        string title
        text message
        string type
        boolean is_read
        datetime created_at
    }

    REVOKED_TOKENS {
        int id PK
        string jti UK
        datetime revoked_at
        datetime expires_at
    }
```

---

## 3. Complaint Workflow State Machine

The platform enforces a deterministic finite state machine (FSM). Unauthorized transitions (e.g. jumping from `Reported` to `Closed`) are blocked server-side:

```mermaid
stateDiagram-v2
    [*] --> Reported : Citizen submits issue

    Reported --> Verified : Admin approves report
    Reported --> Rejected : Admin rejects with reason
    Rejected --> [*] : Terminal state

    Verified --> Assigned : Admin assigns to department staff
    Assigned --> In_Progress : Staff mobilizes on-site
    In_Progress --> Resolved : Staff completes repair & submits proof
    Resolved --> Closed : Admin approves & officially closes
    Closed --> [*] : Terminal state
```

---

## 4. End-to-End Sequence Diagram

```mermaid
sequenceDiagram
    autonumber
    actor Citizen
    actor Admin
    actor Staff
    participant Frontend as React Client
    participant API as Flask REST API
    participant DB as MySQL Database

    Citizen->>Frontend: Fill problem report & attach photo
    Frontend->>API: POST /api/complaints/check-duplicate
    API->>DB: Query open complaints within 30 days
    DB-->>API: Active complaints in category
    API-->>Frontend: Duplicate similarity score (e.g., 20% - Safe)
    Frontend->>API: POST /api/complaints (Multipart)
    API->>DB: INSERT into complaints (status='Reported')
    API->>DB: INSERT into complaint_history
    API->>DB: INSERT notification for Citizen & Admin
    API-->>Frontend: 201 Created (Code: FN-2026-0001)

    Admin->>Frontend: Inspect unverified queue
    Frontend->>API: POST /api/complaints/1/verify
    API->>DB: UPDATE complaints status='Verified'
    Admin->>Frontend: Assign to Field Staff
    Frontend->>API: POST /api/complaints/1/assign (staff_id=2)
    API->>DB: UPDATE complaints (staff_id=2, status='Assigned')
    API->>DB: INSERT notification for Staff & Citizen

    Staff->>Frontend: View assigned work orders
    Frontend->>API: POST /api/complaints/1/status (status='In Progress')
    API->>DB: UPDATE status='In Progress'
    Staff->>Frontend: Complete work & attach resolution photo
    Frontend->>API: POST /api/complaints/1/status (status='Resolved', remarks, photo)
    API->>DB: UPDATE status='Resolved', resolution_image_path
    API->>DB: INSERT notification for Citizen & Admin

    Admin->>Frontend: Review resolution proof & close
    Frontend->>API: POST /api/complaints/1/close
    API->>DB: UPDATE status='Closed', closed_at=NOW()
    API-->>Frontend: 200 OK (Closed successfully)
```

---

## 5. Duplicate Complaint Detection Engine

To prevent municipal departments from being overwhelmed by multiple duplicate reports of the same pothole or burst water pipe, FixNear implements a composite matching algorithm:

### Algorithm Specification:
1. **Category Filter**: Matches only unresolved complaints in the identical municipal category.
2. **Configurable Time Horizon**: Inspects reports within the last $N$ days (default: 30 days, status $\notin$ `['Closed', 'Rejected']`).
3. **Location Weight ($45\%$)**:
   - Address Token Jaccard Similarity:
     $$J(A_{in}, A_{cand}) = \frac{|A_{in} \cap A_{cand}|}{|A_{in} \cup A_{cand}|}$$
   - String Sequence Ratio (`difflib.SequenceMatcher`).
   - Haversine Geospatial Distance Boost:
     - Distance $\le 150\text{m} \implies \text{Location Score} = 0.95$
     - Distance $\le 350\text{m} \implies \text{Location Score} = 0.75$
4. **Content Weight ($55\%$)**:
   - Title and description normalized word token intersection after removing civic stop words (`road`, `street`, `near`, `opposite`, etc.).
5. **Thresholding**:
   - Composite Score $\ge 55\%$ triggers citizen pre-submission warning modal and sets `is_potential_duplicate = 1` for administrative review.

