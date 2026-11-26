#!/usr/bin/env python3
"""
FixNear — Reset Demo Passwords Script
Resets or provisions all documented demo accounts (Admin, Staff, Citizen)
with valid bcrypt password hashes and sets is_active = 1.
Safe to run at any time via CLI.
"""

import os
import sys

# Ensure backend directory is in sys.path
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, BASE_DIR)

from app import create_app
from app.models.db import query_db, execute_db
from app.utils.security import hash_password

DEMO_ACCOUNTS = [
    {
        "name": "Super Admin",
        "email": "admin@fixnear.gov.in",
        "role": "admin",
        "password": "Admin@123",
        "phone": "+91 98765 43210",
        "department": "Administration"
    },
    {
        "name": "Vikram Verma",
        "email": "vikram.roads@fixnear.gov.in",
        "role": "staff",
        "password": "Staff@123",
        "phone": "+91 98765 43211",
        "department": "Roads & Streetlights"
    },
    {
        "name": "Rajesh Sharma",
        "email": "rajesh.sharma@fixnear.gov.in",
        "role": "staff",
        "password": "Staff@123",
        "phone": "+91 98765 43212",
        "department": "Water & Drainage"
    },
    {
        "name": "Priya Patel",
        "email": "priya.patel@fixnear.gov.in",
        "role": "staff",
        "password": "Staff@123",
        "phone": "+91 98765 43213",
        "department": "Sanitation & Garbage"
    },
    {
        "name": "Amit Kumar",
        "email": "amit.kumar@gmail.com",
        "role": "citizen",
        "password": "Citizen@123",
        "phone": "+91 98765 43214",
        "department": None
    },
    {
        "name": "Sneha Reddy",
        "email": "sneha.reddy@gmail.com",
        "role": "citizen",
        "password": "Citizen@123",
        "phone": "+91 98765 43215",
        "department": None
    },
    {
        "name": "Vikram Malhotra",
        "email": "vikram.m@gmail.com",
        "role": "citizen",
        "password": "Citizen@123",
        "phone": "+91 98765 43216",
        "department": None
    }
]

def reset_demo_passwords():
    app = create_app()
    with app.app_context():
        print("=====================================================================")
        print(" FixNear — Resetting Demo Accounts & Passwords")
        print("=====================================================================")
        
        for acc in DEMO_ACCOUNTS:
            email = acc["email"].strip().lower()
            pwd = acc["password"]
            role = acc["role"].strip().lower()
            name = acc["name"]
            phone = acc["phone"]
            dept = acc.get("department")
            hashed = hash_password(pwd)
            
            existing = query_db("SELECT id, name, email, role, is_active FROM users WHERE LOWER(TRIM(email)) = %s", (email,), one=True)
            if existing:
                execute_db(
                    """
                    UPDATE users
                    SET password_hash = %s, is_active = 1, role = %s, name = %s, phone = %s,
                        approval_status = 'approved', department = %s
                    WHERE id = %s
                    """,
                    (hashed, role, name, phone, dept, existing["id"])
                )
                action = "UPDATED"
            else:
                execute_db(
                    """
                    INSERT INTO users (name, email, password_hash, phone, role, approval_status, department, is_active, created_at)
                    VALUES (%s, %s, %s, %s, %s, 'approved', %s, 1, NOW())
                    """,
                    (name, email, hashed, phone, role, dept)
                )
                action = "CREATED"
            
            print(f" [{action}] Role: {role:<8} | Email: {email:<30} | Password: {pwd}")
            
        print("=====================================================================")
        print(" [SUCCESS] All demo passwords have been reset with bcrypt hashes!")
        print("=====================================================================")

if __name__ == "__main__":
    reset_demo_passwords()

