#!/usr/bin/env python3
import os
import tempfile
import unittest

import app as app_module


class TestCartAjaxSync(unittest.TestCase):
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

    def test_ajax_update_and_remove(self):
        # Ensure product 1 exists
        with app_module.app.app_context():
            db = app_module.get_db()
            p = db.execute("SELECT id, price_eur FROM products ORDER BY id LIMIT 1").fetchone()
            self.assertIsNotNone(p)
            pid = p["id"]
            price = int(p["price_eur"])

        # Add product to cart via regular POST
        resp = self.client.post(f"/cart/add/{pid}", data={"qty": 2}, follow_redirects=True)
        self.assertIn(resp.status_code, (200, 302))

        # Update quantity via AJAX endpoint
        resp = self.client.post(f"/cart/update/{pid}", data={"qty": 3})
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertIsNotNone(data)
        self.assertTrue(data.get("success", False))
        self.assertEqual(data.get("cart_count"), 3)
        self.assertEqual(data.get("item_subtotal"), price * 3)

        # Now remove item by setting qty=0
        resp = self.client.post(f"/cart/update/{pid}", data={"qty": 0})
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertIsNotNone(data)
        self.assertTrue(data.get("success", False))
        self.assertEqual(data.get("cart_count"), 0)


if __name__ == "__main__":
    unittest.main()
