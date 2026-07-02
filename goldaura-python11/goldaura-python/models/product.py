from database.db import get_db


def get_product(product_id):
    return get_db().execute("SELECT * FROM products WHERE id=?", (product_id,)).fetchone()


def get_product_by_slug(slug):
    return get_db().execute("SELECT * FROM products WHERE slug=?", (slug,)).fetchone()


def get_product_images(product_id):
    return get_db().execute(
        "SELECT * FROM product_images WHERE product_id=? ORDER BY sort_order ASC",
        (product_id,),
    ).fetchall()


def get_product_color_images(product_color_id):
    return get_db().execute(
        "SELECT * FROM product_color_images WHERE product_color_id=? ORDER BY sort_order ASC",
        (product_color_id,),
    ).fetchall()


def get_product_colors(product_id):
    return get_db().execute(
        "SELECT * FROM product_colors WHERE product_id=? ORDER BY is_default DESC, name ASC",
        (product_id,),
    ).fetchall()


def get_product_gallery(product_id):
    rows = get_product_images(product_id)
    if rows:
        return [row["image_path"] for row in rows]
    product = get_product(product_id)
    if product and product["image"]:
        return [img.strip() for img in product["image"].split(",") if img.strip()]
    return []


def get_product_primary_image(product_id):
    gallery = get_product_gallery(product_id)
    return gallery[0] if gallery else ""


def get_products(limit=None, category_id=None):
    query = "SELECT * FROM products"
    params = []
    if category_id is not None:
        query += " WHERE category_id=?"
        params.append(category_id)
    if limit is not None:
        query += " LIMIT ?"
        params.append(limit)
    return get_db().execute(query, params).fetchall()


def create_product(payload):
    db = get_db()
    cursor = db.execute(
        "INSERT INTO products(slug, name, category, category_id, price_eur, old_price_eur, image, description, stock) VALUES (?,?,?,?,?,?,?,?,?)",
        (
            payload["slug"],
            payload["name"],
            payload.get("category", ""),
            payload.get("category_id"),
            payload.get("price_eur", 0),
            payload.get("old_price_eur", 0),
            payload.get("image", ""),
            payload.get("description", ""),
            payload.get("stock", 25),
        ),
    )
    db.commit()
    return cursor.lastrowid


def update_product(product_id, payload):
    db = get_db()
    fields = []
    values = []
    for key in ["slug", "name", "category", "category_id", "price_eur", "old_price_eur", "image", "description", "stock"]:
        if key in payload:
            fields.append(f"{key} = ?")
            values.append(payload[key])
    if not fields:
        return False
    values.append(product_id)
    db.execute(f"UPDATE products SET {', '.join(fields)} WHERE id=?", values)
    db.commit()
    return True


def delete_product(product_id):
    db = get_db()
    db.execute("DELETE FROM products WHERE id=?", (product_id,))
    db.commit()
    return True
