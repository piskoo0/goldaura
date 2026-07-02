import os
import tempfile
import unittest
from unittest.mock import patch

import app as app_module


class TestPasswordResetFlow(unittest.TestCase):
    def setUp(self):
        self.temp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.temp_db.close()
        app_module.DB_PATH = self.temp_db.name
        with app_module.app.app_context():
            app_module.init_db()
            db = app_module.get_db()
            db.execute(
                "INSERT INTO users(username, email, password_hash, full_name) VALUES (?,?,?,?)",
                ("alice", "user@example.com", "hash", "Alice"),
            )
            db.commit()
        self.client = app_module.app.test_client()

    def tearDown(self):
        try:
            os.remove(self.temp_db.name)
        except OSError:
            pass

    def test_forgot_password_generates_token_and_sends_email(self):
        with patch("blueprints.auth.routes.send_password_reset_email", return_value=(True, None)) as mocked_send:
            response = self.client.post(
                "/forgot-password",
                data={"email": "user@example.com"},
                follow_redirects=True,
            )

        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        self.assertIn("Si un compte existe", body)

        with app_module.app.app_context():
            user = app_module.get_db().execute(
                "SELECT password_reset_token, password_reset_sent_at FROM users WHERE email=?",
                ("user@example.com",),
            ).fetchone()
            self.assertTrue(user["password_reset_token"])
            self.assertTrue(user["password_reset_sent_at"])

        mocked_send.assert_called_once()
        args, kwargs = mocked_send.call_args
        self.assertEqual(args[0], "user@example.com")
        self.assertIn("/reset-password/", args[1])
        self.assertIs(args[2], app_module.get_settings)
        self.assertEqual(kwargs, {})

    def test_forgot_password_handles_invalid_email_gracefully(self):
        with patch("blueprints.auth.routes.send_password_reset_email", return_value=(True, None)) as mocked_send:
            response = self.client.post(
                "/forgot-password",
                data={"email": "missing@example.com"},
                follow_redirects=True,
            )

        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        self.assertIn("Si un compte existe", body)
        mocked_send.assert_not_called()
