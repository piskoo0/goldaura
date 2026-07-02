import os
import sys
import tempfile
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import app as app_module
from utils.common import format_moroccan_phone, is_valid_moroccan_phone, normalize_phone_value


class TestPhoneNormalization(unittest.TestCase):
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

    def test_normalize_phone_returns_e164_for_valid_phone(self):
        self.assertEqual(normalize_phone_value("0600000002"), "+212600000002")

    def test_normalize_phone_falls_back_to_raw_value_for_unparseable_input(self):
        raw_phone = "not-a-phone"
        self.assertEqual(normalize_phone_value(raw_phone), raw_phone)

    def test_valid_moroccan_phone_accepts_local_and_international_formats(self):
        self.assertTrue(is_valid_moroccan_phone("06 00 00 00 02"))
        self.assertTrue(is_valid_moroccan_phone("+212600000002"))
        self.assertTrue(is_valid_moroccan_phone("00212600000002"))

    def test_valid_moroccan_phone_rejects_invalid_numbers(self):
        self.assertFalse(is_valid_moroccan_phone("12345"))
        self.assertFalse(is_valid_moroccan_phone("+33123456789"))

    def test_format_moroccan_phone_returns_international_format(self):
        self.assertEqual(format_moroccan_phone("0600000002"), "+212 6 00 00 00 02")
        self.assertEqual(format_moroccan_phone("+212600000002"), "+212 6 00 00 00 02")

    def test_registration_rejects_invalid_moroccan_phone(self):
        response = self.client.post(
            "/register",
            data={
                "username": "newuser",
                "email": "newuser@example.com",
                "password": "StrongPass123!@",
                "full_name": "New User",
                "phone": "not-a-phone",
            },
            follow_redirects=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("Numéro de téléphone marocain invalide.", response.data.decode("utf-8"))
        with app_module.app.app_context():
            user = app_module.get_db().execute("SELECT phone FROM users WHERE username=?", ("newuser",)).fetchone()
            self.assertIsNone(user)
