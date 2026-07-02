import os
import tempfile
import unittest
from unittest.mock import patch

import app as app_module
from services.auth_service import register_user


class TestOrderTracking(unittest.TestCase):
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

    def _create_customer(self, username="customer", email="customer@example.com"):
        with app_module.app.app_context():
            user_id = register_user(username, email, "StrongPass1!", "Customer")
            return user_id

    def _create_admin(self):
        with app_module.app.app_context():
            user_id = register_user("admin", "admin@example.com", "StrongPass1!", "Admin")
            app_module.get_db().execute("UPDATE users SET is_admin=1, role='administrator' WHERE id=?", (user_id,))
            app_module.get_db().commit()
            return user_id

    def _login(self, user_id):
        with self.client.session_transaction() as sess:
            sess["user_id"] = user_id

    def _create_super_ceo(self):
        with app_module.app.app_context():
            user_id = register_user("superceo", "superceo@example.com", "StrongPass1!", "Super CEO")
            app_module.get_db().execute("UPDATE users SET role='super_ceo' WHERE id=?", (user_id,))
            app_module.get_db().commit()
            return user_id

    def _seed_cart(self):
        with self.client.session_transaction() as sess:
            sess["cart"] = {"1": 1}

    def test_guest_checkout_sends_confirmation_email_and_creates_order(self):
        self._seed_cart()
        with patch("services.email_service.send_smtp_message", return_value=(True, None)):
            response = self.client.post(
                "/checkout",
                data={
                    "full_name": "Guest User",
                    "phone": "0600000000",
                    "email": "guest@example.com",
                    "address": "1 Rue de Paris",
                    "city": "Casablanca",
                    "zip": "20000",
                    "country": "Maroc",
                    "payment_method": "Carte",
                },
                follow_redirects=True,
            )
        self.assertEqual(response.status_code, 200)
        with app_module.app.app_context():
            order = app_module.get_db().execute("SELECT * FROM orders WHERE email=?", ("guest@example.com",)).fetchone()
            self.assertIsNotNone(order)
            self.assertEqual(order["status"], "pending")

    def test_logged_in_customer_can_view_orders_and_tracking(self):
        user_id = self._create_customer("customer", "customer@example.com")
        self._login(user_id)
        self._seed_cart()
        with patch("services.email_service.send_smtp_message", return_value=(True, None)):
            self.client.post(
                "/checkout",
                data={
                    "full_name": "Customer User",
                    "phone": "0600000000",
                    "email": "customer@example.com",
                    "address": "2 Rue de Paris",
                    "city": "Rabat",
                    "zip": "10000",
                    "country": "Maroc",
                    "payment_method": "Paiement à la livraison",
                },
                follow_redirects=True,
            )
        with app_module.app.app_context():
            order = app_module.get_db().execute("SELECT id FROM orders WHERE user_id=?", (user_id,)).fetchone()
        orders_response = self.client.get("/account/orders")
        self.assertEqual(orders_response.status_code, 200)
        detail_response = self.client.get(f"/account/orders/{order['id']}")
        self.assertEqual(detail_response.status_code, 200)
        tracking_response = self.client.get(f"/account/orders/{order['id']}/tracking")
        self.assertEqual(tracking_response.status_code, 200)

    def test_checkout_prefills_logged_in_customer_information(self):
        user_id = self._create_customer("customer2", "prefill@example.com")
        with app_module.app.app_context():
            db = app_module.get_db()
            db.execute(
                "UPDATE users SET full_name=?, phone=? WHERE id=?",
                ("Customer Prefill", "0600012345", user_id),
            )
            db.commit()
        self._login(user_id)
        self._seed_cart()

        response = self.client.get("/checkout")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'value="Customer Prefill"', response.data)
        self.assertIn(b'value="0600012345"', response.data)
        self.assertIn(b'value="prefill@example.com"', response.data)
        self.assertIn(b'value="Maroc"', response.data)

        with patch("services.email_service.send_smtp_message", return_value=(True, None)):
            self.client.post(
                "/checkout",
                data={
                    "full_name": "Customer Prefill",
                    "phone": "0600099999",
                    "email": "prefill@example.com",
                    "address": "1 Rue Test",
                    "city": "Rabat",
                    "zip": "10000",
                    "country": "Maroc",
                    "payment_method": "Carte",
                },
                follow_redirects=True,
            )
        with app_module.app.app_context():
            order = app_module.get_db().execute("SELECT * FROM orders WHERE user_id=?", (user_id,)).fetchone()
            self.assertIsNotNone(order)
            self.assertEqual(order["phone"], "0600099999")
            self.assertEqual(order["address"], "1 Rue Test")
            self.assertEqual(order["city"], "Rabat")
            self.assertEqual(order["zip"], "10000")
            self.assertEqual(order["country"], "Maroc")

    def test_admin_status_update_records_history_and_sends_email(self):
        user_id = self._create_customer("buyer", "buyer@example.com")
        self._login(user_id)
        self._seed_cart()
        with patch("services.email_service.send_smtp_message", return_value=(True, None)):
            self.client.post(
                "/checkout",
                data={
                    "full_name": "Buyer User",
                    "phone": "0600000000",
                    "email": "buyer@example.com",
                    "address": "3 Rue de Paris",
                    "city": "Marrakech",
                    "zip": "40000",
                    "country": "Maroc",
                    "payment_method": "Virement bancaire",
                },
                follow_redirects=True,
            )
        with app_module.app.app_context():
            order = app_module.get_db().execute("SELECT id FROM orders WHERE email=?", ("buyer@example.com",)).fetchone()
            admin_id = self._create_admin()
        self._login(admin_id)
        with patch("services.email_service.send_smtp_message", return_value=(True, None)):
            response = self.client.post(
                f"/admin/orders/{order['id']}/status",
                data={"status": "shipped", "payment_status": "paid"},
                follow_redirects=True,
            )
        self.assertEqual(response.status_code, 200)
        with app_module.app.app_context():
            updated = app_module.get_db().execute("SELECT status, tracking_number FROM orders WHERE id=?", (order["id"],)).fetchone()
            history = app_module.get_db().execute("SELECT * FROM order_status_history WHERE order_id=?", (order["id"],)).fetchall()
            self.assertEqual(updated["status"], "shipped")
            self.assertTrue(updated["tracking_number"])
            self.assertTrue(history)

    def test_customer_cannot_access_someone_else_s_order(self):
        user_one = self._create_customer("user1", "user1@example.com")
        user_two = self._create_customer("user2", "user2@example.com")
        self._login(user_one)
        self._seed_cart()
        with patch("services.email_service.send_smtp_message", return_value=(True, None)):
            self.client.post(
                "/checkout",
                data={
                    "full_name": "User One",
                    "phone": "0600000000",
                    "email": "user1@example.com",
                    "address": "4 Rue de Paris",
                    "city": "Tangier",
                    "zip": "90000",
                    "country": "Maroc",
                    "payment_method": "Carte",
                },
                follow_redirects=True,
            )
        with app_module.app.app_context():
            order = app_module.get_db().execute("SELECT id FROM orders WHERE email=?", ("user1@example.com",)).fetchone()
        self._login(user_two)
        response = self.client.get(f"/account/orders/{order['id']}")
        self.assertEqual(response.status_code, 404)

    def test_customer_cannot_access_other_users_order_tracking(self):
        user_one = self._create_customer("user1", "user1@example.com")
        user_two = self._create_customer("user2", "user2@example.com")
        self._login(user_one)
        self._seed_cart()
        with patch("services.email_service.send_smtp_message", return_value=(True, None)):
            self.client.post(
                "/checkout",
                data={
                    "full_name": "User One",
                    "phone": "0600000000",
                    "email": "user1@example.com",
                    "address": "4 Rue de Paris",
                    "city": "Tangier",
                    "zip": "90000",
                    "country": "Maroc",
                    "payment_method": "Carte",
                },
                follow_redirects=True,
            )
        with app_module.app.app_context():
            order = app_module.get_db().execute("SELECT id FROM orders WHERE email=?", ("user1@example.com",)).fetchone()
        self._login(user_two)
        response = self.client.get(f"/account/orders/{order['id']}/tracking")
        self.assertEqual(response.status_code, 403)

    def test_admin_can_access_any_order_tracking(self):
        customer_id = self._create_customer("user1", "user1@example.com")
        admin_id = self._create_admin()
        self._login(customer_id)
        self._seed_cart()
        with patch("services.email_service.send_smtp_message", return_value=(True, None)):
            self.client.post(
                "/checkout",
                data={
                    "full_name": "User One",
                    "phone": "0600000000",
                    "email": "user1@example.com",
                    "address": "4 Rue de Paris",
                    "city": "Tangier",
                    "zip": "90000",
                    "country": "Maroc",
                    "payment_method": "Carte",
                },
                follow_redirects=True,
            )
        with app_module.app.app_context():
            order = app_module.get_db().execute("SELECT id FROM orders WHERE email=?", ("user1@example.com",)).fetchone()
        self._login(admin_id)
        response = self.client.get(f"/account/orders/{order['id']}/tracking")
        self.assertEqual(response.status_code, 200)

    def test_super_ceo_can_access_any_order_tracking(self):
        customer_id = self._create_customer("user2", "user2@example.com")
        super_ceo_id = self._create_super_ceo()
        self._login(customer_id)
        self._seed_cart()
        with patch("services.email_service.send_smtp_message", return_value=(True, None)):
            self.client.post(
                "/checkout",
                data={
                    "full_name": "User Two",
                    "phone": "0600000000",
                    "email": "user2@example.com",
                    "address": "5 Rue de Paris",
                    "city": "Rabat",
                    "zip": "80000",
                    "country": "Maroc",
                    "payment_method": "Carte",
                },
                follow_redirects=True,
            )
        with app_module.app.app_context():
            order = app_module.get_db().execute("SELECT id FROM orders WHERE email=?", ("user2@example.com",)).fetchone()
        self._login(super_ceo_id)
        response = self.client.get(f"/account/orders/{order['id']}/tracking")
        self.assertEqual(response.status_code, 200)

    def test_order_tracking_returns_404_for_missing_order(self):
        user = self._create_customer("customer", "customer@example.com")
        self._login(user)
        response = self.client.get("/account/orders/999999/tracking")
        self.assertEqual(response.status_code, 404)
