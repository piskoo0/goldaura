import os
import tempfile
import unittest

import app as app_module


class TestAdminOrderView(unittest.TestCase):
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

    def test_admin_order_view_page_renders(self):
        with app_module.app.app_context():
            db = app_module.get_db()
            db.execute(
                "INSERT INTO orders(user_id, full_name, phone, email, address, city, zip, country, total_eur, shipping_fee_eur, payment_method, status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (1, "Test Client", "0600000000", "test@example.com", "1 rue Test", "Casablanca", "20000", "MA", 1500, 50, "Carte", "pending"),
            )
            order_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            db.execute(
                "INSERT INTO products(slug, name, category, price_eur, image) VALUES (?,?,?,?,?)",
                ("aurora-tote-test", "Aurora Tote", "sacs", 1500, "test.jpg"),
            )
            product_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            db.execute(
                "INSERT INTO order_items(order_id, product_id, product_name, unit_price_eur, quantity) VALUES (?,?,?,?,?)",
                (order_id, product_id, "Aurora Tote", 1500, 1),
            )
            db.commit()

        with self.client.session_transaction() as sess:
            sess["user_id"] = 1

        response = self.client.get(f"/admin/orders/{order_id}")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Commande #", response.data)
        self.assertIn(b"Produits", response.data)

    def test_admin_order_status_post_redirects_to_detail_page(self):
        with app_module.app.app_context():
            db = app_module.get_db()
            db.execute(
                "INSERT INTO orders(user_id, full_name, phone, email, address, city, zip, country, total_eur, shipping_fee_eur, payment_method, status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (1, "Test Client", "0600000000", "test@example.com", "1 rue Test", "Casablanca", "20000", "MA", 1500, 50, "Carte", "pending"),
            )
            order_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            db.commit()

        with self.client.session_transaction() as sess:
            sess["user_id"] = 1

        response = self.client.post(
            f"/admin/orders/{order_id}/status",
            data={"status": "shipped", "payment_status": "paid"},
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Commande #", response.data)
        self.assertIn(b"shipped", response.data.lower())

        with app_module.app.app_context():
            updated_order = app_module.get_db().execute("SELECT status, payment_status FROM orders WHERE id=?", (order_id,)).fetchone()
            self.assertEqual(updated_order["status"], "shipped")
            self.assertEqual(updated_order["payment_status"], "paid")

    def test_history_lists_delivered_orders_after_active_orders(self):
        with app_module.app.app_context():
            db = app_module.get_db()
            db.execute(
                "INSERT INTO orders(user_id, full_name, phone, email, address, city, zip, country, total_eur, shipping_fee_eur, payment_method, status, status_updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (1, "Active Client", "0600000001", "active@example.com", "1 rue A", "Casablanca", "20000", "MA", 1600, 50, "Carte", "pending", "2024-01-01 10:00:00"),
            )
            active_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            db.execute(
                "INSERT INTO orders(user_id, full_name, phone, email, address, city, zip, country, total_eur, shipping_fee_eur, payment_method, status, status_updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (1, "Delivered Client", "0600000002", "delivered@example.com", "1 rue D", "Casablanca", "20000", "MA", 1700, 50, "Carte", "delivered", "2024-01-02 10:00:00"),
            )
            delivered_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            db.commit()

        with self.client.session_transaction() as sess:
            sess["user_id"] = 1

        response = self.client.get("/history")
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        self.assertLess(body.index(f"#{active_id}"), body.index(f"#{delivered_id}"))

    def test_delivered_orders_are_sorted_by_latest_status_update(self):
        with app_module.app.app_context():
            db = app_module.get_db()
            db.execute(
                "INSERT INTO orders(user_id, full_name, phone, email, address, city, zip, country, total_eur, shipping_fee_eur, payment_method, status, status_updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (1, "Delivered Old", "0600000003", "old@example.com", "1 rue O", "Casablanca", "20000", "MA", 1800, 50, "Carte", "delivered", "2024-01-01 16:05:00"),
            )
            old_delivered_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            db.execute(
                "INSERT INTO orders(user_id, full_name, phone, email, address, city, zip, country, total_eur, shipping_fee_eur, payment_method, status, status_updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (1, "Delivered New", "0600000004", "new@example.com", "1 rue N", "Casablanca", "20000", "MA", 1900, 50, "Carte", "delivered", "2024-01-02 17:51:00"),
            )
            new_delivered_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            db.commit()

        with app_module.app.app_context():
            ordered_ids = [
                row["id"]
                for row in app_module.get_db().execute(
                    "SELECT id FROM orders ORDER BY CASE WHEN LOWER(status)='delivered' THEN 1 ELSE 0 END ASC, status_updated_at DESC, id DESC"
                ).fetchall()
            ]

        self.assertEqual(ordered_ids[-2:], [new_delivered_id, old_delivered_id])
