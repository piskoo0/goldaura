import os
import tempfile
import unittest
from datetime import datetime, timedelta

from flask import url_for

import app as app_module


class SettingsSaveTests(unittest.TestCase):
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

    def test_admin_settings_post_persists_values(self):
        with self.client.session_transaction() as sess:
            sess["user_id"] = 1

        response = self.client.post(
            "/admin/settings",
            data={
                "shipping_threshold_eur": "1234",
                "shipping_fee_eur": "56",
            },
            follow_redirects=True,
        )

        self.assertEqual(response.status_code, 200)
        with app_module.app.app_context():
            row = app_module.get_db().execute("SELECT * FROM settings LIMIT 1").fetchone()
            self.assertEqual(row["shipping_threshold_eur"], 1234)
            self.assertEqual(row["shipping_fee_eur"], 56)

    def test_admin_about_redirect_preserves_selected_tab(self):
        with self.client.session_transaction() as sess:
            sess["user_id"] = 1

        response = self.client.post(
            "/admin/about?tab=hero",
            data={
                "title": "Titre de test",
                "subtitle": "Sous-titre de test",
                "summary": "Résumé de test",
                "highlighted_value": "Valeur",
                "alignment": "left",
            },
            follow_redirects=False,
        )

        self.assertEqual(response.status_code, 302)
        self.assertIn("/admin/about?tab=hero", response.headers.get("Location", ""))

    def test_shipping_calculation_endpoint_returns_effective_fee(self):
        with app_module.app.app_context():
            db = app_module.get_db()
            db.execute(
                "INSERT INTO products(slug, name, category, price_eur, old_price_eur, image) VALUES (?,?,?,?,?,?)",
                ("test-shipping", "Test Shipping", "accessoires", 50, 60, "test.jpg"),
            )
            product_id = db.execute("SELECT id FROM products WHERE slug=?", ("test-shipping",)).fetchone()["id"]
            db.execute("INSERT INTO shipping_cities(city, fee_eur) VALUES (?, ?)", ("Casablanca", 10))
            db.commit()

        with self.client.session_transaction() as sess:
            sess["cart"] = {str(product_id): 1}

        response = self.client.get(
            f"/shipping/calculate?city=Casablanca&payment_method=Carte"
        )
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["subtotal"], 50)
        self.assertEqual(data["shipping"], 10)
        self.assertEqual(data["grand"], 60)

    def test_mobile_whatsapp_button_uses_settings_number(self):
        with self.client.session_transaction() as sess:
            sess["user_id"] = 1

        response = self.client.post(
            "/admin/settings",
            data={
                "shipping_threshold_eur": "500",
                "shipping_fee_eur": "15",
                "shop_whatsapp": "+212 6 00 00 00 02",
            },
            follow_redirects=True,
        )

        self.assertEqual(response.status_code, 200)

        homepage = self.client.get("/")
        self.assertEqual(homepage.status_code, 200)
        self.assertIn(b"https://wa.me/212600000002", homepage.data)
        self.assertIn(b"mobile-bottom-nav__center--whatsapp", homepage.data)

    def test_mobile_whatsapp_button_disables_when_number_missing(self):
        homepage = self.client.get("/")

        self.assertEqual(homepage.status_code, 200)
        self.assertIn(b"mobile-bottom-nav__center--disabled", homepage.data)
        self.assertNotIn(b"https://wa.me/", homepage.data)

    def test_admin_settings_persists_instagram_url(self):
        with self.client.session_transaction() as sess:
            sess["user_id"] = 1

        response = self.client.post(
            "/admin/settings",
            data={
                "shipping_threshold_eur": "500",
                "shipping_fee_eur": "15",
                "instagram_url": "https://www.instagram.com/goldaura",
            },
            follow_redirects=True,
        )

        self.assertEqual(response.status_code, 200)
        with app_module.app.app_context():
            row = app_module.get_db().execute("SELECT instagram_url FROM settings LIMIT 1").fetchone()
            self.assertEqual(row["instagram_url"], "https://www.instagram.com/goldaura")

        response = self.client.get("/admin/settings")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"https://www.instagram.com/goldaura", response.data)

    def test_maintenance_mode_blocks_public_pages_but_allows_admin(self):
        with self.client.session_transaction() as sess:
            sess["user_id"] = 1

        reopen_at = datetime.now() + timedelta(hours=1)
        response = self.client.post(
            "/admin/settings",
            data={
                "shipping_threshold_eur": "500",
                "shipping_fee_eur": "15",
                "maintenance_mode_enabled": "1",
                "maintenance_message": "Maintenance en cours",
                "maintenance_end_at": reopen_at.strftime("%Y-%m-%dT%H:%M"),
            },
            follow_redirects=True,
        )

        self.assertEqual(response.status_code, 200)
        with app_module.app.app_context():
            settings = app_module.get_settings()
            self.assertTrue(settings["maintenance_mode_enabled"])
            self.assertEqual(settings["maintenance_message"], "Maintenance en cours")

        with self.client.session_transaction() as sess:
            sess.pop("user_id", None)

        public_response = self.client.get("/boutique")
        self.assertEqual(public_response.status_code, 503)
        self.assertIn(b"Notre boutique est actuellement en maintenance.", public_response.data)

        with self.client.session_transaction() as sess:
            sess["user_id"] = 1

        admin_response = self.client.get("/admin/dashboard")
        self.assertEqual(admin_response.status_code, 200)
        self.assertIn(b"Tableau de bord premium", admin_response.data)

    def test_legacy_monetary_values_are_converted_to_mad(self):
        with app_module.app.app_context():
            db = app_module.get_db()
            db.execute(
                "INSERT INTO products(slug, name, category, price_eur, old_price_eur, image) VALUES (?,?,?,?,?,?)",
                ("legacy-product", "Legacy", "sacs", 5000, 7000, "test.jpg"),
            )
            db.execute(
                "INSERT INTO settings(shipping_threshold_eur, shipping_fee_eur) VALUES (?, ?)",
                (50000, 1500),
            )
            db.commit()
            app_module.convert_legacy_monetary_values(db)
            db.commit()

            product = db.execute("SELECT price_eur, old_price_eur FROM products WHERE slug=?", ("legacy-product",)).fetchone()
            settings = db.execute("SELECT shipping_threshold_eur, shipping_fee_eur FROM settings LIMIT 1").fetchone()
            self.assertEqual(product["price_eur"], 50)
            self.assertEqual(product["old_price_eur"], 70)
            self.assertEqual(settings["shipping_threshold_eur"], 500)
            self.assertEqual(settings["shipping_fee_eur"], 15)

    def test_payment_method_normalization_maps_legacy_values(self):
        self.assertEqual(app_module.normalize_payment_method_value("PayPal"), "Carte")
        self.assertEqual(app_module.normalize_payment_method_value("cash on delivery"), "Paiement à la livraison")
        self.assertEqual(app_module.normalize_payment_method_value("bank transfer"), "Virement bancaire")
        self.assertEqual(app_module.normalize_payment_method_value("unknown method"), "Carte")

    def test_normalize_existing_payment_methods_updates_existing_orders(self):
        with app_module.app.app_context():
            db = app_module.get_db()
            legacy_methods = ["PayPal", "cash on delivery", "bank transfer", ""]
            for method in legacy_methods:
                db.execute(
                    "INSERT INTO orders(user_id, full_name, phone, email, address, city, zip, country, total_eur, shipping_fee_eur, payment_method, status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (1, "Test Client", "0600000000", "test@example.com", "1 rue Test", "Casablanca", "20000", "MA", 1500, 0, method, "pending"),
                )
            db.commit()
            app_module.normalize_existing_payment_methods(db)
            rows = db.execute("SELECT payment_method FROM orders ORDER BY id").fetchall()
            self.assertEqual([row["payment_method"] for row in rows], ["Carte", "Paiement à la livraison", "Virement bancaire", "Carte"])

    def test_admin_settings_persists_city_pricing_options(self):
        with self.client.session_transaction() as sess:
            sess["user_id"] = 1

        response = self.client.post(
            "/admin/settings",
            data={
                "shipping_threshold_eur": "500",
                "shipping_fee_eur": "15",
                "shipping_city_pricing": "0",
                "shipping_unknown_city_fee": "20",
            },
            follow_redirects=True,
        )

        self.assertEqual(response.status_code, 200)
        with app_module.app.app_context():
            row = app_module.get_db().execute("SELECT shipping_city_pricing, shipping_unknown_city_fee FROM settings LIMIT 1").fetchone()
            self.assertEqual(row["shipping_city_pricing"], 0)
            self.assertEqual(row["shipping_unknown_city_fee"], 20)

    def test_admin_settings_persists_boolean_flags(self):
        with self.client.session_transaction() as sess:
            sess["user_id"] = 1

        response = self.client.post(
            "/admin/settings",
            data={
                "shipping_threshold_eur": "500",
                "shipping_fee_eur": "15",
                "checkout_require_account": "1",
                "security_2fa": "1",
                "notification_new_customer": "1",
                "product_out_of_stock": "1",
            },
            follow_redirects=True,
        )

        self.assertEqual(response.status_code, 200)
        with app_module.app.app_context():
            settings = app_module.get_settings()
            self.assertTrue(settings["checkout_require_account"])
            self.assertTrue(settings["security_2fa"])
            self.assertTrue(settings["notification_new_customer"])
            self.assertTrue(settings["product_out_of_stock"])

            response = self.client.get("/admin/settings")
            self.assertEqual(response.status_code, 200)
            self.assertIn(b"checkout_require_account", response.data)

    def test_admin_settings_persists_monitoring_flags(self):
        with self.client.session_transaction() as sess:
            sess["user_id"] = 1

        response = self.client.post(
            "/admin/settings",
            data={
                "shipping_threshold_eur": "500",
                "shipping_fee_eur": "15",
                "notification_system_errors": "1",
                "notification_security_alerts": "1",
                "notification_login_failure": "1",
            },
            follow_redirects=True,
        )

        self.assertEqual(response.status_code, 200)
        with app_module.app.app_context():
            settings = app_module.get_settings()
            self.assertTrue(settings["notification_system_errors"])
            self.assertTrue(settings["notification_security_alerts"])
            self.assertTrue(settings["notification_login_failure"])

            response = self.client.get("/admin/settings")
            self.assertEqual(response.status_code, 200)
            self.assertIn(b"notification_system_errors", response.data)
            self.assertIn(b"notification_security_alerts", response.data)

    def test_admin_order_status_page_renders(self):
        with app_module.app.app_context():
            db = app_module.get_db()
            db.execute(
                "INSERT INTO orders(user_id, full_name, phone, email, address, city, zip, country, total_eur, shipping_fee_eur, payment_method, status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (1, "Test Client", "0600000000", "test@example.com", "1 rue Test", "Casablanca", "20000", "MA", 1500, 0, "Carte", "pending"),
            )
            db.commit()
            order_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]

        with self.client.session_transaction() as sess:
            sess["user_id"] = 1

        response = self.client.get(f"/admin/orders/{order_id}/status")
        self.assertEqual(response.status_code, 200)

    def test_admin_navigation_routes_are_registered(self):
        with app_module.app.test_request_context():
            self.assertEqual(url_for("admin_products"), "/admin/products")
            self.assertEqual(url_for("admin_dashboard"), "/admin/dashboard")
            self.assertEqual(url_for("admin_statistics"), "/admin/statistics")

    def test_admin_header_logo_links_to_dashboard(self):
        with self.client.session_transaction() as sess:
            sess["user_id"] = 1

        response = self.client.get("/admin/dashboard")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn('admin-logo-link', html)
        self.assertIn('href="/admin/dashboard"', html)

    def test_non_goldaura_super_ceo_cannot_assign_ceo_role(self):
        with app_module.app.app_context():
            db = app_module.get_db()
            db.execute(
                "INSERT INTO users(email, username, password_hash, full_name, role, is_admin, is_active) VALUES (?,?,?,?,?,?,1)",
                (
                    "altceo@example.com",
                    "altceo",
                    app_module.generate_password_hash("secret123"),
                    "Alt CEO",
                    app_module.ROLE_SUPER_CEO,
                    1,
                ),
            )
            db.commit()
            actor_id = db.execute("SELECT id FROM users WHERE username=?", ("altceo",)).fetchone()["id"]

        with self.client.session_transaction() as sess:
            sess["user_id"] = actor_id

        response = self.client.post(
            "/admin/users",
            data={
                "action": "add",
                "email": "target@example.com",
                "username": "targetuser",
                "password": "secret123",
                "full_name": "Target User",
                "phone": "",
                "role": app_module.ROLE_CEO,
                "q": "",
                "filter": "all",
            },
            follow_redirects=True,
        )

        self.assertEqual(response.status_code, 200)
        with app_module.app.app_context():
            user = app_module.get_db().execute("SELECT id FROM users WHERE username=?", ("targetuser",)).fetchone()
            self.assertIsNone(user)

    def test_goldaura_is_seeded_as_super_ceo(self):
        with app_module.app.app_context():
            row = app_module.get_db().execute(
                "SELECT username, role, is_admin FROM users WHERE username=? COLLATE NOCASE",
                ("goldaura",),
            ).fetchone()
            self.assertIsNotNone(row)
            self.assertEqual(row["role"], app_module.ROLE_SUPER_CEO)
            self.assertEqual(row["is_admin"], 1)


if __name__ == "__main__":
    unittest.main()
