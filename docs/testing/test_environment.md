# FixNear — Test Environment Specification

This document details the exact software environment, runtime versions, dependencies, and hardware configuration used for auditing, test execution, security scanning, and verification of **FixNear — Local Problem Reporting and Complaint Tracking Platform**.

---

## 1. Operating System & Host Environment

| Parameter | Specification |
| :--- | :--- |
| **Operating System** | Microsoft Windows (Windows 11 64-bit) |
| **Command Shell** | Windows PowerShell 5.1 / PowerShell 7 |
| **Primary Repository Root** | `D:\FixNear` |
| **Synchronized Mirror** | `C:\Users\singa\FixNear` |
| **Active Storage Volumes** | `D:\` (127.4 GB Free), `C:\` (3.0 GB Free) |

---

## 2. Runtime Environments & Toolchains

| Component | Tool / Engine | Version | Binary Path / Location |
| :--- | :--- | :--- | :--- |
| **Python Runtime** | CPython | `3.12.10` | `D:\FixNear\backend\venv\Scripts\python.exe` |
| **Node.js Runtime** | Node.js (V8) | `v24.20.0` | System PATH (`C:\Program Files\nodejs\node.exe`) |
| **Node Package Manager**| npm | `11.19.0` | System PATH (`C:\Program Files\nodejs\npm.cmd`) |
| **Python Virtualenv** | venv (isolated) | `3.12.10` | `D:\FixNear\backend\venv` |

---

## 3. Installed Backend Packages & Dependencies

Generated from `D:\FixNear\backend\venv\Scripts\pip.exe list`:

| Package Name | Version | Role in FixNear Architecture |
| :--- | :--- | :--- |
| `Flask` | `3.0.3` | Core WSGI REST Web Framework |
| `Flask-JWT-Extended` | `4.6.0` | JSON Web Token (JWT) RBAC Authentication & Session State |
| `Flask-Cors` | `4.0.1` | Cross-Origin Resource Sharing Protection |
| `bcrypt` | `4.1.3` | Cryptographic Salted Password Hashing |
| `PyMySQL` | `1.1.1` | Pure-Python MySQL Client Engine |
| `mysql-connector-python` | `8.3.0` | Official Oracle MySQL Driver Interface |
| `python-dotenv` | `1.0.1` | Environment Variable Configuration (`.env`) |
| `waitress` | `3.0.2` | Production-Grade Multi-Threaded WSGI HTTP Server |
| `requests` | `2.32.3` | HTTP Automation Client for End-to-End Suite |
| `pytest` | `8.2.2` | Automated Unit & Integration Testing Framework |
| `pytest-cov` | `7.1.0` | Automated Test Code Coverage Engine |
| `bandit` | `1.9.4` | Static Application Security Testing (SAST) Scanner |
| `pip-audit` | `2.10.1` | Vulnerability & Advisory Scanner for Python Packages |
| `Werkzeug` | `3.0.3` | WSGI Web Utilities & Request Router |

---

## 4. Frontend Tooling & Libraries

Extracted from `D:\FixNear\frontend\package.json`:

| Dependency | Version | Role in Frontend Architecture |
| :--- | :--- | :--- |
| `react` | `^18.3.1` | Declarative Component-Based View Layer |
| `react-dom` | `^18.3.1` | DOM Renderer for React |
| `vite` | `^5.4.21` | High-Performance Development Server & Bundler |
| `react-router-dom` | `^6.22.3` | Client-Side Declarative Routing & Protected Guards |
| `axios` | `^1.7.9` | Promise-Based HTTP Client with Auth Interceptors |
| `recharts` | `^2.12.7` | Composable SVG Civic Analytics Charts (Area, Bar, Pie) |
| `lucide-react` | `^0.344.0` | Accessible Icon Suite |

---

## 5. Database Subsystem

| Parameter | Specification |
| :--- | :--- |
| **Primary Target Database** | MySQL 8.0+ (`utf8mb4_unicode_ci`) |
| **Standalone / Fallback Engine** | SQLite 3 (Automatic dynamic detection & schema initialization) |
| **Active SQLite Database File** | `D:\FixNear\database\fixnear.db` |
| **Primary DDL Schema File** | `D:\FixNear\database\schema.sql` |
| **Baseline Seed Data File** | `D:\FixNear\database\seed.sql` |
| **Idempotent Seeder Script** | `D:\FixNear\database\seed_demo_data.py` |
| **Password Safe Reset CLI** | `D:\FixNear\backend\scripts\reset_demo_passwords.py` |

---

## 6. Active Live Ports & Process Topology

| Service | Port | Endpoint URL | Process Information |
| :--- | :--- | :--- | :--- |
| **FixNear Flask API Server** | `5000` | `http://127.0.0.1:5000/api` | Python 3.12 daemon running `app.py` |
| **FixNear Vite React Client** | `5173` | `http://127.0.0.1:5173/` | Node.js daemon running `vite --host 127.0.0.1` |
| **Vite Dev Reverse Proxy** | `5173` | `/api -> http://localhost:5000` | Transparent proxy in `vite.config.js` |

