# FixNear — Entity-Relationship (ER) Diagram

The relational data model consists of 6 primary entities enforcing referential integrity with foreign keys, constraints, and performance indexes.

```mermaid
erDiagram
    USERS ||--o{ COMPLAINTS : "submits"
    USERS ||--o{ COMPLAINTS : "assigned_to"
    USERS ||--o{ COMPLAINT_STATUS_HISTORY : "changed_by"
    USERS ||--o{ NOTIFICATIONS : "receives"
    CATEGORIES ||--o{ COMPLAINTS : "categorizes"
    COMPLAINTS ||--o{ COMPLAINTS : "duplicate_of"
    COMPLAINTS ||--o{ COMPLAINT_STATUS_HISTORY : "has_history"
    COMPLAINTS ||--o{ NOTIFICATIONS : "triggers"

    USERS {
        int id PK
        varchar name
        varchar email UK
        varchar password_hash
        varchar phone
        enum role "citizen, staff, admin"
        tinyint is_active
        datetime created_at
    }

    CATEGORIES {
        int id PK
        varchar name UK
        varchar description
        datetime created_at
    }

    COMPLAINTS {
        int id PK
        varchar complaint_code UK
        int user_id FK
        int category_id FK
        varchar title
        text description
        varchar location_text
        decimal latitude
        decimal longitude
        varchar image_path
        enum priority "low, medium, high, urgent"
        enum status "Reported, Verified, Assigned, In Progress, Resolved, Closed, Rejected"
        int assigned_staff_id FK
        text resolution_notes
        int duplicate_of FK
        datetime created_at
        datetime updated_at
    }

    COMPLAINT_STATUS_HISTORY {
        int id PK
        int complaint_id FK
        varchar old_status
        varchar new_status
        int changed_by FK
        text remarks
        datetime changed_at
    }

    NOTIFICATIONS {
        int id PK
        int user_id FK
        int complaint_id FK
        text message
        tinyint is_read
        datetime created_at
    }

    REVOKED_TOKENS {
        int id PK
        varchar jti UK
        datetime revoked_at
        datetime expires_at
    }
```

