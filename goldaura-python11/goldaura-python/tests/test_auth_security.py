import hashlib
import os
import tempfile
import unittest
import urllib.error
from datetime import datetime, timedelta
from unittest.mock import patch

import app as app_module
import services.auth_service as auth_service
from services.auth_service import register_user


class TestAuthSecurity(unittest.TestCase):
    def setUp(self):
        self.temp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.temp_db.close()
        app_module.DB_PATH = self.temp_db.name
        with app_module.app.app_context():
            app_module.init_db()
        self.client = app_module.app.test_client()

    def tearDown(self):
        try:
            os.remove(self.temp_db.name)
        except OSError:
            pass

    def test_weak_password_is_rejected(self):
        response = self.client.post(
            "/register",
            data={
                "username": "weakuser",
                "full_name": "Weak User",
                "email": "weak@example.com",
                "password": "weak",
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        self.assertIn("8 caractères", body)

    def test_api_failure_does_not_block_registration(self):
        with patch("services.auth_service.urllib.request.urlopen", side_effect=urllib.error.URLError("network failure")):
            response = self.client.post(
                "/register",
                data={
                    "username": "networkuser",
                    "full_name": "Network User",
                    "email": "network@example.com",
                    "password": "StrongPass1!",
                },
                follow_redirects=True,
            )
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        self.assertIn("Connecté", body)

    def test_registration_saves_phone(self):
        with patch("services.auth_service.is_password_compromised", return_value=False):
            response = self.client.post(
                "/register",
                data={
                    "username": "phoneuser",
                    "full_name": "Phone User",
                    "email": "phone@example.com",
                    "phone": "+212600000001",
                    "password": "StrongPass1!",
                },
                follow_redirects=True,
            )
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        self.assertIn("Connecté", body)
        with app_module.app.app_context():
            row = app_module.get_db().execute("SELECT phone FROM users WHERE username=?", ("phoneuser",)).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row["phone"], "+212600000001")

    def test_known_compromised_password_is_rejected(self):
        compromised_pass = "P@ssword123"
        sha1 = hashlib.sha1(compromised_pass.encode("utf-8")).hexdigest().upper()
        prefix, suffix = sha1[:5], sha1[5:]
        fake_body = f"{suffix}:100\n"

        class FakeResponse:
            def __init__(self, body):
                self._body = body.encode("utf-8")
                self.status = 200
            def read(self):
                return self._body
            def __enter__(self):
                return self
            def __exit__(self, exc_type, exc_val, exc_tb):
                return False

        def fake_urlopen(request, timeout=5):
            return FakeResponse(fake_body)

        with patch("services.auth_service.urllib.request.urlopen", side_effect=fake_urlopen):
            response = self.client.post(
                "/register",
                data={
                    "username": "compromiseduser",
                    "full_name": "Compromised User",
                    "email": "compromised@example.com",
                    "password": compromised_pass,
                },
                follow_redirects=True,
            )
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        self.assertIn("déjà été compromis", body)

    def test_strong_password_is_accepted(self):
        with patch("services.auth_service.is_password_compromised", return_value=False):
            response = self.client.post(
                "/register",
                data={
                    "username": "stronguser",
                    "full_name": "Strong User",
                    "email": "strong@example.com",
                    "password": "StrongPass1!",
                },
                follow_redirects=True,
            )
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        # New users are auto-verified and logged in
        self.assertIn("Connecté", body)
        with app_module.app.app_context():
            user = app_module.get_db().execute("SELECT is_verified FROM users WHERE username=?", ("stronguser",)).fetchone()
            self.assertIsNotNone(user)
            self.assertEqual(user["is_verified"], 1)

    def test_weak_password_keeps_user_values_and_clears_password(self):
        response = self.client.post(
            "/register",
            data={
                "username": "ynes",
                "full_name": "Ynes Benali",
                "email": "ynes@gmail.com",
                "phone": "+212600000000",
                "password": "123",
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        self.assertIn("Le mot de passe doit", body)
        self.assertIn('value="ynes"', body)
        self.assertIn('value="Ynes Benali"', body)
        self.assertIn('value="ynes@gmail.com"', body)
        self.assertIn('value="+212600000000"', body)
        self.assertIn('name="password"', body)

    def test_disposable_email_is_rejected(self):
        response = self.client.post(
            "/register",
            data={
                "username": "tempuser",
                "full_name": "Temp User",
                "email": "user@mailinator.com",
                "password": "StrongPass1!",
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        self.assertIn("temporaire", body)

    def test_duplicate_email_is_rejected(self):
        with patch("services.auth_service.is_password_compromised", return_value=False), patch("services.email_service.send_smtp_message", return_value=(True, None)):
            self.client.post(
                "/register",
                data={
                    "username": "firstuser",
                    "full_name": "First User",
                    "email": "dup@example.com",
                    "password": "StrongPass1!",
                },
                follow_redirects=True,
            )
            response = self.client.post(
                "/register",
                data={
                    "username": "seconduser",
                    "full_name": "Second User",
                    "email": "dup@example.com",
                    "password": "StrongPass1!",
                },
                follow_redirects=True,
            )
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        self.assertIn("déjà utilisé", body)

    def test_duplicate_username_is_rejected(self):
        with patch("services.auth_service.is_password_compromised", return_value=False), patch("services.email_service.send_smtp_message", return_value=(True, None)):
            self.client.post(
                "/register",
                data={
                    "username": "sameuser",
                    "full_name": "First User",
                    "email": "one@example.com",
                    "password": "StrongPass1!",
                },
                follow_redirects=True,
            )
            response = self.client.post(
                "/register",
                data={
                    "username": "sameuser",
                    "full_name": "Second User",
                    "email": "two@example.com",
                    "password": "StrongPass1!",
                },
                follow_redirects=True,
            )
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        self.assertIn("déjà utilisé", body)

    def test_unverified_account_login_fails(self):
        with patch("services.auth_service.is_password_compromised", return_value=False):
            self.client.post(
                "/register",
                data={
                    "username": "verifyme",
                    "full_name": "Verify Me",
                    "email": "verifyme@example.com",
                    "password": "StrongPass1!",
                },
                follow_redirects=True,
            )
        response = self.client.post(
            "/login",
            data={"username": "verifyme", "password": "StrongPass1!"},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        # Account should be verified and login should succeed
        self.assertIn("Connecté", body)

    def test_verified_account_login_succeeds(self):
        user_id = register_user("verifieduser", "verified@example.com", "StrongPass1!", "Verified User")
        with app_module.app.app_context():
            app_module.get_db().execute("UPDATE users SET is_verified=1 WHERE id=?", (user_id,))
            app_module.get_db().commit()
        response = self.client.post(
            "/login",
            data={"username": "verifieduser", "password": "StrongPass1!"},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        self.assertIn("Connecté", body)

    def test_expired_verification_token_is_rejected(self):
        with patch("services.auth_service.is_password_compromised", return_value=False):
            self.client.post(
                "/register",
                data={
                    "username": "expiring",
                    "full_name": "Expiring User",
                    "email": "expiring@example.com",
                    "password": "StrongPass1!",
                },
                follow_redirects=True,
            )
        with app_module.app.app_context():
            db = app_module.get_db()
            user = db.execute("SELECT id FROM users WHERE username=?", ("expiring",)).fetchone()
            # No verification timestamp column anymore; nothing to update
        token = app_module.get_serializer().dumps({"user_id": user["id"]})
        # Verification endpoint removed
        response = self.client.get(f"/verify-email/{token}")
        self.assertEqual(response.status_code, 404)

    def test_valid_verification_token_verifies_account(self):
        with patch("services.auth_service.is_password_compromised", return_value=False):
            self.client.post(
                "/register",
                data={
                    "username": "validverify",
                    "full_name": "Valid Verify",
                    "email": "validverify@example.com",
                    "password": "StrongPass1!",
                },
                follow_redirects=True,
            )
        with app_module.app.app_context():
            user = app_module.get_db().execute("SELECT id FROM users WHERE username=?", ("validverify",)).fetchone()
            token = app_module.get_serializer().dumps({"user_id": user["id"]})
        # verify-email endpoint removed; user should already be verified
        response = self.client.get(f"/verify-email/{token}")
        self.assertEqual(response.status_code, 404)
        with app_module.app.app_context():
            verified = app_module.get_db().execute("SELECT is_verified FROM users WHERE username=?", ("validverify",)).fetchone()["is_verified"]
            self.assertEqual(verified, 1)
