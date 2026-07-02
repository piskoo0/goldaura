def test_shipping_prices_seeded(app):
    db = app.get_db()
    row = db.execute("SELECT city, price FROM shipping_prices WHERE city = ?", ("Casablanca",)).fetchone()
    assert row is not None
    assert row['city'] == 'Casablanca'
    assert isinstance(row['price'], int)

def test_get_shipping_fee(app):
    from app import get_shipping_fee
    fee = get_shipping_fee('Casablanca')
    assert fee is not None
    assert isinstance(fee, int)