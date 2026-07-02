from database.db import get_db


def get_settings_row():
    return get_db().execute("SELECT * FROM settings LIMIT 1").fetchone()


def get_shipping_cities():
    return get_db().execute("SELECT * FROM shipping_cities ORDER BY city").fetchall()


def get_shipping_city_by_name(city):
    return get_db().execute(
        "SELECT * FROM shipping_cities WHERE city=? COLLATE NOCASE",
        (city,),
    ).fetchone()


def get_shipping_fee(city):
    db = get_db()
    row = db.execute(
        "SELECT fee_eur FROM shipping_cities WHERE city=? COLLATE NOCASE",
        (city,),
    ).fetchone()
    if row is not None:
        fee = row["fee_eur"] if "fee_eur" in row.keys() else None
        if fee is not None:
            return int(fee)

    row = db.execute(
        "SELECT price FROM shipping_prices WHERE city=? COLLATE NOCASE",
        (city,),
    ).fetchone()
    if row is not None:
        price = row["price"] if "price" in row.keys() else None
        if price is not None:
            return int(price)

    return None


def has_shipping_postal_codes_for_city(city_id):
    row = get_db().execute(
        "SELECT 1 FROM shipping_postal_codes WHERE shipping_city_id=? LIMIT 1",
        (city_id,),
    ).fetchone()
    return bool(row)


def is_postal_code_valid_for_city(city_id, postal_code):
    from utils.common import normalize_postal_code
    normalized = normalize_postal_code(postal_code)
    if not normalized:
        return False
    rows = get_db().execute(
        "SELECT postal_code FROM shipping_postal_codes WHERE shipping_city_id=?",
        (city_id,),
    ).fetchall()
    for row in rows:
        stored = str(row["postal_code"]).strip()
        if not stored:
            continue
        if "-" in stored:
            parts = [part.strip() for part in stored.split("-", 1)]
            if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
                lower = parts[0].zfill(5)
                upper = parts[1].zfill(5)
                if lower <= normalized <= upper:
                    return True
        elif normalize_postal_code(stored) == normalized:
            return True
    return False
