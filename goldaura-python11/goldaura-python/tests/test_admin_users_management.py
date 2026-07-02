import os
import sys
import tempfile
import unittest

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import app as app_module


class TestAdminUsersManagement(unittest.TestCase):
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

    def _login_as_admin(self):
        with self.client.session_transaction() as sess:
            sess["user_id"] = 1

    def test_add_administrator(self):
        self._login_as_admin()
        response = self.client.post(
            "/admin/users/administrator/add",
            data={
                "email": "admin2@example.com",
                "username": "admin2",
                "password": "secret123",
                "full_name": "Admin Two",
                "phone": "0600000002",
                "role": "administrator",
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        with app_module.app.app_context():
            user = app_module.get_db().execute("SELECT email, role, is_admin FROM users WHERE username=?", ("admin2",)).fetchone()
            self.assertEqual(user["email"], "admin2@example.com")
            self.assertEqual(user["role"], "administrator")
            self.assertEqual(user["is_admin"], 1)

    def test_edit_administrator(self):
        self._login_as_admin()
        with app_module.app.app_context():
            db = app_module.get_db()
            db.execute(
                "INSERT INTO users(email, username, password_hash, full_name, phone, role, is_admin, is_active) VALUES (?,?,?,?,?,?,?,1)",
                ("admin-edit@example.com", "admin-edit", "hash", "Admin Edit", "0600000003", "administrator", 1),
            )
            admin_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            db.commit()

        response = self.client.post(
            f"/admin/users/administrator/{admin_id}/edit",
            data={
                "email": "admin-updated@example.com",
                "username": "admin-updated",
                "full_name": "Admin Updated",
                "phone": "0600000004",
                "password": "",
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        with app_module.app.app_context():
            updated = app_module.get_db().execute("SELECT email, username, full_name, phone FROM users WHERE id=?", (admin_id,)).fetchone()
            self.assertEqual(updated["email"], "admin-updated@example.com")
            self.assertEqual(updated["username"], "admin-updated")
            self.assertEqual(updated["full_name"], "Admin Updated")

    def test_cancel_administrator_edit(self):
        self._login_as_admin()
        with app_module.app.app_context():
            db = app_module.get_db()
            db.execute(
                "INSERT INTO users(email, username, password_hash, full_name, phone, role, is_admin, is_active) VALUES (?,?,?,?,?,?,?,1)",
                ("admin-cancel@example.com", "admin-cancel", "hash", "Admin Cancel", "0600000005", "administrator", 1),
            )
            admin_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            db.commit()

        response = self.client.get(f"/admin/users?edit_admin={admin_id}")
        body = response.get_data(as_text=True)
        self.assertIn('id="adminEditPanel"', body)
        self.assertIn('name="admin_edit_email"', body)

        cancel_response = self.client.get("/admin/users")
        cancel_body = cancel_response.get_data(as_text=True)
        self.assertNotIn('id="adminEditPanel"', cancel_body)
        self.assertIn('id="adminAddForm"', cancel_body)

    def test_add_client(self):
        self._login_as_admin()
        response = self.client.post(
            "/admin/users/client/add",
            data={
                "email": "client2@example.com",
                "username": "client2",
                "password": "secret123",
                "full_name": "Client Two",
                "phone": "0600000006",
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        with app_module.app.app_context():
            user = app_module.get_db().execute("SELECT email, role, is_admin FROM users WHERE username=?", ("client2",)).fetchone()
            self.assertEqual(user["email"], "client2@example.com")
            self.assertEqual(user["role"], "customer")
            self.assertEqual(user["is_admin"], 0)

    def test_edit_client(self):
        self._login_as_admin()
        with app_module.app.app_context():
            db = app_module.get_db()
            db.execute(
                "INSERT INTO users(email, username, password_hash, full_name, phone, role, is_admin, is_active) VALUES (?,?,?,?,?,?,?,1)",
                ("client-edit@example.com", "client-edit", "hash", "Client Edit", "0600000007", "customer", 0),
            )
            client_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            db.commit()

        response = self.client.post(
            f"/admin/users/client/{client_id}/edit",
            data={
                "email": "client-updated@example.com",
                "username": "client-updated",
                "full_name": "Client Updated",
                "phone": "0600000008",
                "password": "",
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        with app_module.app.app_context():
            updated = app_module.get_db().execute("SELECT email, username, full_name, phone FROM users WHERE id=?", (client_id,)).fetchone()
            self.assertEqual(updated["email"], "client-updated@example.com")
            self.assertEqual(updated["username"], "client-updated")
            self.assertEqual(updated["full_name"], "Client Updated")

    def test_cancel_client_edit(self):
        self._login_as_admin()
        with app_module.app.app_context():
            db = app_module.get_db()
            db.execute(
                "INSERT INTO users(email, username, password_hash, full_name, phone, role, is_admin, is_active) VALUES (?,?,?,?,?,?,?,1)",
                ("client-cancel@example.com", "client-cancel", "hash", "Client Cancel", "0600000009", "customer", 0),
            )
            client_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            db.commit()

        response = self.client.get(f"/admin/users?edit_client={client_id}")
        body = response.get_data(as_text=True)
        self.assertIn('id="clientEditPanel"', body)
        self.assertIn('name="client_edit_email"', body)

        cancel_response = self.client.get("/admin/users")
        cancel_body = cancel_response.get_data(as_text=True)
        self.assertNotIn('id="clientEditPanel"', cancel_body)
        self.assertIn('id="clientAddForm"', cancel_body)

    def test_administrator_form_never_fills_client_form(self):
        self._login_as_admin()
        with app_module.app.app_context():
            db = app_module.get_db()
            db.execute(
                "INSERT INTO users(email, username, password_hash, full_name, phone, role, is_admin, is_active) VALUES (?,?,?,?,?,?,?,1)",
                ("admin-form@example.com", "admin-form", "hash", "Admin Form", "0600000010", "administrator", 1),
            )
            admin_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            db.commit()

        response = self.client.get(f"/admin/users?edit_admin={admin_id}")
        body = response.get_data(as_text=True)
        self.assertIn('name="admin_edit_email"', body)
        self.assertNotIn('name="client_edit_email"', body)
        self.assertNotIn('id="clientEditPanel"', body)

    def test_client_form_never_fills_administrator_form(self):
        self._login_as_admin()
        with app_module.app.app_context():
            db = app_module.get_db()
            db.execute(
                "INSERT INTO users(email, username, password_hash, full_name, phone, role, is_admin, is_active) VALUES (?,?,?,?,?,?,?,1)",
                ("client-form@example.com", "client-form", "hash", "Client Form", "0600000011", "customer", 0),
            )
            client_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            db.commit()

        response = self.client.get(f"/admin/users?edit_client={client_id}")
        body = response.get_data(as_text=True)
        self.assertIn('name="client_edit_email"', body)
        self.assertNotIn('name="admin_edit_email"', body)
        self.assertNotIn('id="adminEditPanel"', body)

    def test_user_details_endpoint_returns_summary_payload(self):
        self._login_as_admin()
        with app_module.app.app_context():
            db = app_module.get_db()
            db.execute(
                "INSERT INTO users(email, username, password_hash, full_name, phone, role, is_admin, is_active) VALUES (?,?,?,?,?,?,?,1)",
                ("detail-client@example.com", "detail-client", "hash", "Detail Client", "0600000012", "customer", 0),
            )
            client_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            db.execute(
                "INSERT INTO products(slug, name, category, price_eur, image) VALUES (?,?,?,?,?)",
                ("detail-product", "Detail Product", "accessories", 1200, "product.jpg"),
            )
            product_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            db.execute(
                "INSERT INTO orders(user_id, full_name, phone, email, address, city, zip, country, total_eur, shipping_fee_eur, payment_method, status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (client_id, "Detail Client", "0600000012", "detail-client@example.com", "1 rue Test", "Casablanca", "20000", "MA", 1400, 50, "Carte", "delivered"),
            )
            db.execute(
                "INSERT INTO orders(user_id, full_name, phone, email, address, city, zip, country, total_eur, shipping_fee_eur, payment_method, status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (client_id, "Detail Client", "0600000012", "detail-client@example.com", "2 rue Test", "Rabat", "10000", "MA", 1800, 50, "Carte", "pending"),
            )
            db.execute("INSERT INTO favorites(user_id, product_id) VALUES (?,?)", (client_id, product_id))
            db.commit()

        response = self.client.get(f"/admin/users/{client_id}/details")
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["id"], client_id)
        self.assertEqual(payload["total_orders"], 2)
        self.assertEqual(payload["favorite_count"], 1)
