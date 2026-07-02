#!/usr/bin/env python3
"""
Test authentication after fixes
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app as app_module
from database.db import get_db

print("\n" + "="*80)
print("TESTING AUTHENTICATION AFTER FIXES")
print("="*80 + "\n")

print("[TEST 1] Check goldaura account in database")
with app_module.app.app_context():
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE username='goldaura'").fetchone()
    if user:
        print(f"    ✓ User found")
        print(f"    Username: {user['username']}")
        print(f"    Email: {user['email']}")
        print(f"    Role: {user['role']}")
        print(f"    Is Verified: {user['is_verified']}")
        print(f"    Is Active: {user['is_active']}")
    else:
        print(f"    ❌ User not found")

print("\n[TEST 2] Test login via HTTP client")
client = app_module.app.test_client()
response = client.post('/login', data={
    'username': 'goldaura',
    'password': '230207'
}, follow_redirects=True)

print(f"    Response status: {response.status_code}")
response_text = response.get_data(as_text=True)

if "Connecté" in response_text or response.status_code == 200:
    print(f"    ✓ Login appears SUCCESSFUL")
    print(f"    Redirect successful")
elif "Identifiants invalides" in response_text:
    print(f"    ❌ Login FAILED with 'Identifiants invalides'")
elif "Veuillez vérifier votre email" in response_text:
    print(f"    ❌ Login FAILED: Email verification required")
else:
    print(f"    ⚠️  Response unclear")
    if "error" in response_text:
        print(f"    Found 'error' in response")

print("\n" + "="*80)
print("TEST COMPLETE")
print("="*80 + "\n")
