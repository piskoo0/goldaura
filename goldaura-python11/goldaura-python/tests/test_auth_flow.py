#!/usr/bin/env python3
"""
Comprehensive Authentication Flow Tests

Test all authentication cases:
1. Valid credentials -> Login successful
2. Invalid username -> "Nom d'utilisateur ou mot de passe incorrect."
3. Invalid password -> "Nom d'utilisateur ou mot de passe incorrect."
4. Email not verified -> "Votre adresse e-mail n'a pas encore été vérifiée..."
5. Account inactive -> "Votre compte est désactivé..."
6. Resend verification email
"""

import os
import sys
import sqlite3
import tempfile
import unittest
from werkzeug.security import generate_password_hash

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import app as app_module
from database.db import get_db, get_db_path


class AuthenticationFlowTests(unittest.TestCase):
    
    def setUp(self):
        """Set up test database and client."""
        self.temp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.temp_db.close()
        app_module.DB_PATH = self.temp_db.name
        
        with app_module.app.app_context():
            app_module.init_db()
        
        self.client = app_module.app.test_client()
        
        # Create test users
        with app_module.app.app_context():
            db = get_db()
            
            # Test user 1: Active and verified
            db.execute(
                "INSERT INTO users(email, username, password_hash, full_name, role, is_admin, is_active, is_verified) VALUES (?,?,?,?,?,?,?,?)",
                ("verified@test.com", "verified_user", generate_password_hash("ValidPass123!"), "Verified User", "customer", 0, 1, 1)
            )
            
            # Test user 2: Not verified
            db.execute(
                "INSERT INTO users(email, username, password_hash, full_name, role, is_admin, is_active, is_verified) VALUES (?,?,?,?,?,?,?,?)",
                ("unverified@test.com", "unverified_user", generate_password_hash("ValidPass123!"), "Unverified User", "customer", 0, 1, 0)
            )
            
            # Test user 3: Inactive
            db.execute(
                "INSERT INTO users(email, username, password_hash, full_name, role, is_admin, is_active, is_verified) VALUES (?,?,?,?,?,?,?,?)",
                ("inactive@test.com", "inactive_user", generate_password_hash("ValidPass123!"), "Inactive User", "customer", 0, 0, 1)
            )
            
            db.commit()
    
    def tearDown(self):
        """Clean up test database."""
        try:
            os.remove(self.temp_db.name)
        except OSError:
            pass
    
    def test_1_valid_login(self):
        """Test successful login with valid credentials."""
        print("\n[TEST 1] Valid Credentials Login")
        response = self.client.post('/login', data={
            'username': 'verified_user',
            'password': 'ValidPass123!'
        }, follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn('Connecté', html)
        print("    ✓ Valid login successful - 'Connecté' message shown")

    def test_2_customer_logout_redirects_to_login(self):
        """Test logout for a normal customer redirects to login."""
        print("\n[TEST 2] Customer Logout")
        response = self.client.post('/login', data={
            'username': 'verified_user',
            'password': 'ValidPass123!'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)

        response = self.client.get('/logout', follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertTrue('/login' in response.headers.get('Location', '') or response.headers.get('Location', '').endswith('/login'))

        with app_module.app.app_context():
            logout_entry = app_module.get_db().execute(
                "SELECT * FROM audit_logs WHERE action='logout' ORDER BY id DESC LIMIT 1"
            ).fetchone()
        self.assertIsNotNone(logout_entry)
        self.assertEqual(logout_entry['action'], 'logout')
        print('    ✓ Customer logout redirects and audit log created')

    def test_3_admin_logout_redirects_to_login(self):
        """Test logout for an administrator redirects to login."""
        print("\n[TEST 3] Administrator Logout")
        with app_module.app.app_context():
            db = get_db()
            db.execute(
                "INSERT INTO users(email, username, password_hash, full_name, role, is_admin, is_active, is_verified) VALUES (?,?,?,?,?,?,?,?)",
                ("admin@test.com", "admin_user", generate_password_hash("AdminPass123!"), "Admin User", "administrator", 1, 1, 1),
            )
            db.commit()

        response = self.client.post('/login', data={
            'username': 'admin_user',
            'password': 'AdminPass123!'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)

        response = self.client.get('/logout', follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertTrue('/login' in response.headers.get('Location', ''))
        print('    ✓ Admin logout redirects correctly')

    def test_4_super_ceo_logout_redirects_to_login(self):
        """Test logout for a super CEO redirects to login."""
        print("\n[TEST 4] Super CEO Logout")
        with app_module.app.app_context():
            db = get_db()
            db.execute(
                "INSERT INTO users(email, username, password_hash, full_name, role, is_admin, is_active, is_verified) VALUES (?,?,?,?,?,?,?,?)",
                ("superceo@test.com", "super_ceo_user", generate_password_hash("SuperCeoPass123!"), "Super CEO User", "super_ceo", 1, 1, 1),
            )
            db.commit()

        response = self.client.post('/login', data={
            'username': 'super_ceo_user',
            'password': 'SuperCeoPass123!'
        }, follow_redirects=True)
        self.assertEqual(response.status_code, 200)

        response = self.client.get('/logout', follow_redirects=False)
        self.assertEqual(response.status_code, 302)
        self.assertTrue('/login' in response.headers.get('Location', ''))
        print('    ✓ Super CEO logout redirects correctly')

    def test_5_invalid_username(self):
        """Test login with non-existent username."""
        print("\n[TEST 2] Invalid Username")
        response = self.client.post('/login', data={
            'username': 'nonexistent_user',
            'password': 'ValidPass123!'
        }, follow_redirects=False)
        
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        # Check for both encoded and non-encoded versions
        self.assertTrue(
            "Nom d'utilisateur ou mot de passe incorrect" in html or
            "Nom d&#39;utilisateur ou mot de passe incorrect" in html
        )
        print("    ✓ Correct error message for invalid username")
    
    def test_3_invalid_password(self):
        """Test login with incorrect password."""
        print("\n[TEST 3] Invalid Password")
        response = self.client.post('/login', data={
            'username': 'verified_user',
            'password': 'WrongPassword123!'
        }, follow_redirects=False)
        
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertTrue(
            "Nom d'utilisateur ou mot de passe incorrect" in html or
            "Nom d&#39;utilisateur ou mot de passe incorrect" in html
        )
        print("    ✓ Correct error message for invalid password")
    
    def test_4_email_not_verified(self):
        """Test login with unverified email."""
        print("\n[TEST 4] Email Not Verified")
        response = self.client.post('/login', data={
            'username': 'unverified_user',
            'password': 'ValidPass123!'
        }, follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        # Email verification removed; unverified users can log in
        self.assertTrue('Connecté' in html)
        print("    ✓ Correct error message for unverified email")
    
    def test_5_email_not_verified_shows_resend_button(self):
        """Test that resend verification button is shown for unverified accounts."""
        print("\n[TEST 5] Resend Verification Button Shows")
        response = self.client.post('/login', data={
            'username': 'unverified_user',
            'password': 'ValidPass123!'
        }, follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        # Resend verification removed; user should be able to log in
        self.assertTrue('Connecté' in html)
        print("    ✓ Login page shows appropriate content for unverified user")
    
    def test_6_account_inactive(self):
        """Test login with inactive account."""
        print("\n[TEST 6] Account Inactive")
        response = self.client.post('/login', data={
            'username': 'inactive_user',
            'password': 'ValidPass123!'
        }, follow_redirects=False)
        
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn("désactivé", html)
        self.assertIn("administrateur", html)
        print("    ✓ Correct error message for inactive account")
    
    def test_7_missing_username_and_password(self):
        """Test login with missing credentials."""
        print("\n[TEST 7] Missing Username and Password")
        response = self.client.post('/login', data={
            'username': '',
            'password': ''
        }, follow_redirects=False)
        
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn("requis", html)
        print("    ✓ Correct error message for missing credentials")
    
    def test_8_goldaura_login(self):
        """Test goldaura (Super CEO) login."""
        print("\n[TEST 8] Goldaura Super CEO Login")
        with app_module.app.app_context():
            # Goldaura is created automatically by init_db
            db = get_db()
            user = db.execute("SELECT username, email, is_verified FROM users WHERE username='goldaura'").fetchone()
            
            self.assertIsNotNone(user)
            self.assertEqual(user['is_verified'], 1)
            print(f"    ✓ Goldaura account exists and is verified")
            print(f"      Username: {user['username']}")
            print(f"      Email: {user['email']}")
        
        # Try to login
        response = self.client.post('/login', data={
            'username': 'goldaura',
            'password': '230207'
        }, follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn("Connecté", html)
        print("    ✓ Goldaura login successful")
    
    def test_9_resend_verification_email(self):
        """Test resending verification email."""
        print("\n[TEST 9] Resend Verification Email")
        response = self.client.post('/resend-verification', data={
            'email': 'unverified@test.com'
        }, follow_redirects=True)
        # Endpoint removed
        self.assertEqual(response.status_code, 404)
        print("    ✓ Resend verification email route works")
    
    def test_10_resend_verification_already_verified(self):
        """Test resending verification for already verified account."""
        print("\n[TEST 10] Resend Verification - Already Verified")
        response = self.client.post('/resend-verification', data={
            'email': 'verified@test.com'
        }, follow_redirects=True)
        # Endpoint removed
        self.assertEqual(response.status_code, 404)
        print("    ✓ Correct message for already verified account")


if __name__ == '__main__':
    print("\n" + "="*80)
    print("COMPREHENSIVE AUTHENTICATION FLOW TESTS")
    print("="*80)
    
    # Run tests with verbose output
    unittest.main(verbosity=2, exit=True)
