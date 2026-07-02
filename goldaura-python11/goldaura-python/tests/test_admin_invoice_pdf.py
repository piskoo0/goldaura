import io


def test_admin_invoice_pdf(app, client, auth_admin):
    # Create a sample order and items using app DB
    db = app.get_db()
    db.execute("INSERT INTO orders(user_id, full_name, email, total_eur, shipping_fee_eur, city) VALUES (?,?,?,?,?,?)", (None, 'Test User', 'test@example.com', 300, 40, 'Casablanca'))
    oid = db.execute("SELECT last_insert_rowid() AS id").fetchone()[0]
    db.execute("INSERT INTO order_items(order_id, product_id, product_name, unit_price_eur, quantity) VALUES (?,?,?,?,?)", (oid, 1, 'Seed Product', 100, 3))
    db.commit()

    rv = client.get(f"/admin/orders/{oid}/invoice.pdf")
    assert rv.status_code == 200
    assert 'application/pdf' in rv.headers.get("Content-Type", '')
    data = rv.data
    assert data and len(data) > 100