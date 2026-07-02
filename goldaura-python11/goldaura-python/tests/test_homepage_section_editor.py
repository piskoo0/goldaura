import os
import tempfile
import unittest

import app as app_module


class TestHomepageSectionEditor(unittest.TestCase):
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

    def _seed_section(self):
        with app_module.app.app_context():
            db = app_module.get_db()
            db.execute("INSERT INTO categories(name) VALUES (?)", ("Sacs",))
            category_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            db.execute(
                "INSERT INTO products(slug, name, category, category_id, price_eur, image) VALUES (?,?,?,?,?,?)",
                ("aurora-tote", "Aurora Tote", "Sacs", category_id, 120, ""),
            )
            product_one_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            db.execute(
                "INSERT INTO products(slug, name, category, category_id, price_eur, image) VALUES (?,?,?,?,?,?)",
                ("nuit-clutch", "Nuit Clutch", "Sacs", category_id, 90, ""),
            )
            product_two_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            db.execute(
                "INSERT INTO homepage_sections(slug, title, subtitle, category_id, sort_order, max_products) VALUES (?,?,?,?,?,?)",
                ("editor-section", "Editor Section", "Section subtitle", category_id, 1, 0),
            )
            section_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            db.execute(
                "INSERT INTO homepage_section_products(section_id, product_id, position) VALUES (?,?,?)",
                (section_id, product_one_id, 0),
            )
            db.execute(
                "INSERT INTO homepage_section_products(section_id, product_id, position) VALUES (?,?,?)",
                (section_id, product_two_id, 1),
            )
            db.commit()
            return section_id, category_id, product_one_id, product_two_id

    def test_edit_page_renders_existing_selection(self):
        section_id, _, product_one_id, product_two_id = self._seed_section()

        with self.client.session_transaction() as sess:
            sess["user_id"] = 1

        response = self.client.get(f"/admin/homepage/section/{section_id}/edit")
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        self.assertIn("Aurora Tote", body)
        self.assertIn("Nuit Clutch", body)
        self.assertIn('name="product_ids[]"', body)
        self.assertIn(str(product_one_id), body)
        self.assertIn(str(product_two_id), body)

    def test_edit_post_persists_product_order_and_homepage_display(self):
        section_id, category_id, product_one_id, product_two_id = self._seed_section()

        with self.client.session_transaction() as sess:
            sess["user_id"] = 1

        response = self.client.post(
            f"/admin/homepage/section/{section_id}/edit",
            data={
                "title": "Updated Section",
                "subtitle": "Reordered subtitle",
                "category_id": str(category_id),
                "sort_order": "7",
                "max_products": "2",
                "product_ids[]": [str(product_two_id), str(product_one_id)],
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)

        with app_module.app.app_context():
            db = app_module.get_db()
            section = db.execute(
                "SELECT title, subtitle, category_id, sort_order, max_products FROM homepage_sections WHERE id = ?",
                (section_id,),
            ).fetchone()
            self.assertEqual(section["title"], "Updated Section")
            self.assertEqual(section["subtitle"], "Reordered subtitle")
            self.assertEqual(section["sort_order"], 7)
            self.assertEqual(section["max_products"], 2)
            rows = db.execute(
                "SELECT product_id FROM homepage_section_products WHERE section_id = ? ORDER BY position ASC",
                (section_id,),
            ).fetchall()
            self.assertEqual([row["product_id"] for row in rows], [product_two_id, product_one_id])

        home_response = self.client.get("/")
        self.assertEqual(home_response.status_code, 200)
        body = home_response.get_data(as_text=True)
        self.assertIn("Updated Section", body)
        self.assertLess(body.index("Nuit Clutch"), body.index("Aurora Tote"))

    def test_create_section_ignores_duplicate_product_ids(self):
        with self.client.session_transaction() as sess:
            sess["user_id"] = 1

        with app_module.app.app_context():
            db = app_module.get_db()
            db.execute("INSERT INTO categories(name) VALUES (?)", ("Sacs",))
            category_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            db.execute(
                "INSERT INTO products(slug, name, category, category_id, price_eur, image) VALUES (?,?,?,?,?,?)",
                ("duplicate-tote", "Duplicate Tote", "Sacs", category_id, 120, ""),
            )
            duplicate_product_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()["id"]
            db.commit()

        response = self.client.post(
            "/admin/homepage/section/new",
            data={
                "title": "Duplicate Section",
                "subtitle": "Test",
                "category_id": str(category_id),
                "sort_order": "1",
                "max_products": "1",
                "product_ids[]": [str(duplicate_product_id), str(duplicate_product_id)],
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)

        with app_module.app.app_context():
            db = app_module.get_db()
            rows = db.execute(
                "SELECT COUNT(*) AS count FROM homepage_section_products WHERE section_id = (SELECT id FROM homepage_sections WHERE slug = ?)",
                ("duplicate-section",),
            ).fetchone()
            self.assertEqual(rows["count"], 1)

    def test_edit_page_removes_invalid_associated_products_on_open(self):
        section_id, category_id, product_one_id, product_two_id = self._seed_section()

        with app_module.app.app_context():
            db = app_module.get_db()
            db.execute('INSERT INTO categories(name) VALUES (?)', ('Accessoires',))
            new_category_id = db.execute('SELECT last_insert_rowid() AS id').fetchone()['id']
            db.execute('UPDATE products SET category = ?, category_id = ? WHERE id = ?', ('Accessoires', new_category_id, product_two_id))
            db.commit()

        with self.client.session_transaction() as sess:
            sess['user_id'] = 1

        response = self.client.get(f'/admin/homepage/section/{section_id}/edit')
        self.assertEqual(response.status_code, 200)
        body = response.get_data(as_text=True)
        self.assertIn('Aurora Tote', body)
        self.assertNotIn('Nuit Clutch', body)
        self.assertIn('1 sélectionné', body)

        with app_module.app.app_context():
            db = app_module.get_db()
            rows = db.execute('SELECT COUNT(*) AS count FROM homepage_section_products WHERE section_id = ?', (section_id,)).fetchone()
            self.assertEqual(rows['count'], 1)

    def test_edit_post_allows_empty_selection_when_category_changes(self):
        section_id, category_id, product_one_id, product_two_id = self._seed_section()

        with app_module.app.app_context():
            db = app_module.get_db()
            db.execute('INSERT INTO categories(name) VALUES (?)', ('Accessoires',))
            new_category_id = db.execute('SELECT last_insert_rowid() AS id').fetchone()['id']
            db.commit()

        with self.client.session_transaction() as sess:
            sess['user_id'] = 1

        response = self.client.post(
            f'/admin/homepage/section/{section_id}/edit',
            data={
                'title': 'Updated Section',
                'subtitle': 'Changed category',
                'category_id': str(new_category_id),
                'sort_order': '1',
                'max_products': '0',
            },
            follow_redirects=True,
        )
        self.assertEqual(response.status_code, 200)

        with app_module.app.app_context():
            db = app_module.get_db()
            section = db.execute('SELECT category_id FROM homepage_sections WHERE id = ?', (section_id,)).fetchone()
            self.assertEqual(section['category_id'], new_category_id)
            rows = db.execute('SELECT COUNT(*) AS count FROM homepage_section_products WHERE section_id = ?', (section_id,)).fetchone()
            self.assertEqual(rows['count'], 0)
