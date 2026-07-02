import json


def test_add_and_remove_product_from_section(app, client, auth_admin):
    db = app.get_db()
    # create a section
    db.execute("INSERT INTO homepage_sections(slug,title,subtitle,sort_order,max_products) VALUES (?,?,?,?,?)", ('test-section', 'Test', '', 0, 10))
    section_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()[0]
    # pick a product id
    product = db.execute("SELECT id FROM products LIMIT 1").fetchone()
    assert product is not None
    pid = product['id']

    # add product via AJAX action
    rv = client.post('/admin/homepage/action', json={'action': 'add_product', 'section_id': section_id, 'product_id': pid})
    assert rv.status_code == 200
    assert rv.json.get('ok')
    row = db.execute('SELECT * FROM homepage_section_products WHERE section_id=? AND product_id=?', (section_id, pid)).fetchone()
    assert row is not None

    # remove product
    rv = client.post('/admin/homepage/action', json={'action': 'remove_product', 'section_id': section_id, 'product_id': pid})
    assert rv.status_code == 200
    assert rv.json.get('ok')
    row = db.execute('SELECT * FROM homepage_section_products WHERE section_id=? AND product_id=?', (section_id, pid)).fetchone()
    assert row is None