from database.db import get_db


def build_order_series(db, period):
    if period == "year":
        rows = db.execute(
            "SELECT strftime('%Y', created_at) AS period, COUNT(*) AS count, SUM(total_eur) AS revenue FROM orders GROUP BY strftime('%Y', created_at) ORDER BY period ASC"
        ).fetchall()
    elif period == "month":
        rows = db.execute(
            "SELECT strftime('%Y-%m', created_at) AS period, COUNT(*) AS count, SUM(total_eur) AS revenue FROM orders GROUP BY strftime('%Y-%m', created_at) ORDER BY period ASC"
        ).fetchall()
    else:
        rows = db.execute(
            "SELECT strftime('%Y-%m-%d', created_at) AS period, COUNT(*) AS count, SUM(total_eur) AS revenue FROM orders GROUP BY strftime('%Y-%m-%d', created_at) ORDER BY period ASC"
        ).fetchall()
    return [
        {"period": row["period"], "count": row["count"], "revenue": row["revenue"] or 0}
        for row in rows
    ]


def get_orders():
    return get_db().execute("SELECT * FROM orders ORDER BY created_at DESC").fetchall()


def create_order(payload):
    db = get_db()
    cursor = db.execute(
        "INSERT INTO orders(user_id, full_name, phone, email, address, city, zip, country, total_eur, shipping_fee_eur, payment_method, payment_status, status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (
            payload.get("user_id"),
            payload.get("full_name"),
            payload.get("phone"),
            payload.get("email"),
            payload.get("address"),
            payload.get("city"),
            payload.get("zip"),
            payload.get("country"),
            payload.get("total_eur", 0),
            payload.get("shipping_fee_eur", 0),
            payload.get("payment_method", "Carte"),
            payload.get("payment_status", "pending"),
            payload.get("status", "pending"),
        ),
    )
    db.commit()
    return cursor.lastrowid


def update_order_status(order_id, status, payment_status=None):
    db = get_db()
    if payment_status is None:
        db.execute("UPDATE orders SET status=? WHERE id=?", (status, order_id))
    else:
        db.execute("UPDATE orders SET status=?, payment_status=? WHERE id=?", (status, payment_status, order_id))
    db.commit()
    return True
