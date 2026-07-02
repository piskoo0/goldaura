#!/usr/bin/env python3
"""
Complete Authentication System Diagnosis Script
"""
import os
import sys
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

# Add the app directory to the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app as app_module
from database.db import get_db_path, get_db
from models.user import get_user_by_username, get_user_by_email
from services.auth_service import authenticate_user

def main():
    print("\n" + "="*80)
    print("AUTHENTICATION SYSTEM DIAGNOSIS")
    print("="*80 + "\n")

# 1. Database Path
print("[1] DATABASE PATH")
    db_path = get_db_path()
print(f"    Database path: {db_path}")
print(f"    Database exists: {os.path.exists(db_path)}")
if os.path.exists(db_path):
    print(f"    Database size: {os.path.getsize(db_path)} bytes\n")
else:
    print("    ❌ DATABASE DOES NOT EXIST!\n")
    sys.exit(1)

# 2. Database Connection
print("[2] DATABASE CONNECTION")
    try:
        con = sqlite3.connect(db_path)
        con.row_factory = sqlite3.Row
        con.execute('PRAGMA foreign_keys = ON')
        print("    ✓ Database connection successful\n")
    except Exception as e:
        print(f"    ❌ Database connection failed: {e}\n")
        sys.exit(1)

# 3. Check if users table exists
print("[3] USERS TABLE")
tables = con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'").fetchall()
if tables:
    print("    ✓ Users table exists")
    # Get table schema
    columns = con.execute("PRAGMA table_info(users)").fetchall()
    print("    Columns:")
    for col in columns:
        print(f"      - {col[1]} ({col[2]})")
    print()
else:
    print("    ❌ Users table does NOT exist!\n")
    sys.exit(1)

# 4. Check if goldaura user exists
print("[4] GOLDAURA USER LOOKUP")
row = con.execute("SELECT * FROM users WHERE username='goldaura' COLLATE NOCASE").fetchone()
if row:
    print("    ✓ User 'goldaura' found in database")
    print(f"    ID: {row['id']}")
    print(f"    Email: {row['email']}")
    print(f"    Username: {row['username']}")
    print(f"    Full Name: {row['full_name']}")
    print(f"    Role: {row['role']}")
    print(f"    Is Admin: {row['is_admin']}")
    print(f"    Is Active: {row['is_active']}")
    try:
        is_verified = row['is_verified']
    except (IndexError, KeyError):
        is_verified = 0
    print(f"    Is Verified: {is_verified}")
    print(f"    Password Hash (first 50 chars): {row['password_hash'][:50]}...")
    print()
    
    # Verify password hash format
    print("[5] PASSWORD HASH VERIFICATION")
    pwd_hash = row['password_hash']
    if pwd_hash.startswith('pbkdf2:sha256:'):
        print(f"    ✓ Password is properly hashed (PBKDF2-SHA256 format)")
    elif pwd_hash.startswith('$2b$') or pwd_hash.startswith('$2a$'):
        print(f"    ✓ Password is properly hashed (Bcrypt format)")
    else:
        print(f"    ⚠️  Password hash format unusual: {pwd_hash[:20]}...")
    print()
    
    # 6. Test password verification
    print("[6] PASSWORD VERIFICATION TEST")
    test_password = "230207"
    result = check_password_hash(pwd_hash, test_password)
    print(f"    Testing password: '{test_password}'")
    print(f"    check_password_hash() result: {result}")
    if result:
        print(f"    ✓ Password is CORRECT\n")
    else:
        print(f"    ❌ Password is INCORRECT\n")
        print("    Generating new hash for debugging...")
        new_hash = generate_password_hash(test_password)
        print(f"    Generated hash: {new_hash[:50]}...\n")
        print(f"    Stored hash:    {pwd_hash[:50]}...\n")
    
    # 7. Status and Role checks
    print("[7] STATUS AND ROLE VERIFICATION")
    if row['is_active'] == 1:
        print(f"    ✓ Account is ACTIVE")
    else:
        print(f"    ❌ Account is INACTIVE")
    
    if row['role'] == 'super_ceo':
        print(f"    ✓ Role is 'super_ceo'")
    else:
        print(f"    ❌ Role is '{row['role']}' (expected 'super_ceo')")
    
    is_verified = row['is_verified']
    if is_verified == 1:
        print(f"    ✓ Account is VERIFIED")
    else:
        print(f"    ⚠️  Account is NOT VERIFIED")
    print()
    
else:
    print("    ❌ User 'goldaura' NOT FOUND in database\n")
    # List all users
    print("    Available users:")
    all_users = con.execute("SELECT id, username, email, role FROM users ORDER BY id").fetchall()
    if all_users:
        for u in all_users:
            print(f"      - ID: {u['id']}, Username: {u['username']}, Email: {u['email']}, Role: {u['role']}")
    else:
        print("      (No users found)")
    print()

# 8. Test authenticate_user directly
print("[8] AUTHENTICATE_USER FUNCTION TEST")
print("    Calling: authenticate_user('goldaura', '230207')")
    with app_module.app.app_context():
        result = authenticate_user('goldaura', '230207')
    if result:
        if isinstance(result, dict) and 'requires_verification' in result:
            print(f"    ❌ Authentication REQUIRES EMAIL VERIFICATION")
            print(f"    Message: Veuillez vérifier votre email avant de vous connecter.")
            print(f"    THIS IS THE LOGIN FAILURE REASON!")
        else:
            print(f"    ✓ Authentication SUCCESSFUL")
            print(f"    User returned: {result.get('username', 'N/A')} ({result.get('email', 'N/A')})")
    else:
        print(f"    ❌ Authentication FAILED")
        print(f"    Result: {result}")
print()

# 9. Summary
print("[9] RESOLUTION")
print()
if is_verified == 0:
    print("    THE PROBLEM:")
    print("    ✗ The goldaura account is NOT VERIFIED (is_verified = 0)")
    print("    ✗ Authentication is blocked until email is verified")
    print("    ✗ This is why login returns 'Identifiants invalides.'")
    print()
    print("    THE SOLUTION:")
    print("    Set is_verified = 1 for the goldaura account")
print()
print()

# Summary
print("="*80)
print("DIAGNOSIS COMPLETE")
print("="*80 + "\n")

    con.close()


if __name__ == '__main__':
    main()
