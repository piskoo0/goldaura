import os
import sqlite3

# This test assumes a running app on http://localhost:5000 and an order with id=1
# It also assumes admin pages are accessible (set up auth/session if needed)

def login_admin(page, base):
    page.goto(f"{base}/login")
    page.fill('input[name="username"]', "goldaura")
    page.fill('input[name="password"]', "230207")
    page.click('form button')
    page.wait_for_load_state("networkidle")


def ensure_order(order_id):
    db_path = os.path.join(os.getcwd(), "instance", "goldaura.db")
    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    try:
        existing = con.execute("SELECT id FROM orders WHERE id=?", (order_id,)).fetchone()
        if existing:
            return order_id
        product = con.execute("SELECT id, name, price_eur FROM products LIMIT 1").fetchone()
        if not product:
            product_id = con.execute(
                "INSERT INTO products(slug, name, category, price_eur, image) VALUES (?, ?, ?, ?, ?)",
                ("e2e-invoice-product", "E2E Invoice Product", "test", 100, "bag-1.jpg"),
            ).lastrowid
            product_name = "E2E Invoice Product"
            unit_price = 100
        else:
            product_id = product["id"]
            product_name = product["name"]
            unit_price = product["price_eur"]
        con.execute(
            "INSERT OR IGNORE INTO orders(id, full_name, phone, email, address, city, zip, country, total_eur, shipping_fee_eur, payment_method, payment_status, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (order_id, "E2E Client", "0600000000", "e2e@example.com", "1 Rue QA", "Casablanca", "20000", "Maroc", unit_price, 0, "Carte", "paid", "pending"),
        )
        con.execute(
            "INSERT INTO order_items(order_id, product_id, product_name, unit_price_eur, quantity) VALUES (?, ?, ?, ?, ?)",
            (order_id, product_id, product_name, unit_price, 1),
        )
        con.commit()
        return order_id
    finally:
        con.close()


def test_invoice_download(page):
    base = os.environ.get('E2E_BASE', 'http://localhost:5000')
    oid = int(os.environ.get('E2E_ORDER_ID', '1'))
    ensure_order(oid)
    login_admin(page, base)
    response = page.goto(f"{base}/admin/orders/{oid}/invoice")
    assert response and response.status == 200
    with page.expect_download(timeout=10000) as download_info:
        page.click('a#downloadPdfBtn')
    download = download_info.value
    path = download.path()
    assert path is not None and os.path.exists(path)
