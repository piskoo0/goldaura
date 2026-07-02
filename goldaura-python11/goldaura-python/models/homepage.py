from database.db import get_db as get_database_db


def get_homepage_sections(db=None):
    if db is None:
        db = get_database_db()
    sections = db.execute("SELECT * FROM homepage_sections ORDER BY sort_order ASC").fetchall()
    result = []
    for section in sections:
        section_id = section["id"] if "id" in section.keys() else section[0]
        limit = int(section["max_products"] if "max_products" in section.keys() else 0)
        products_query = (
            "SELECT p.*, COALESCE(c.name, p.category) AS category_name "
            "FROM homepage_section_products hsp "
            "JOIN products p ON p.id = hsp.product_id "
            "LEFT JOIN categories c ON p.category_id = c.id "
            "WHERE hsp.section_id = ? "
            "ORDER BY hsp.position ASC"
        )
        if limit > 0:
            products = db.execute(products_query + " LIMIT ?", (section_id, limit)).fetchall()
        else:
            products = db.execute(products_query, (section_id,)).fetchall()
        section_data = dict(section)
        section_data["products"] = products
        result.append(section_data)
    return result


def get_homepage_section(section_id, db=None):
    if db is None:
        db = get_database_db()
    return db.execute("SELECT * FROM homepage_sections WHERE id = ?", (section_id,)).fetchone()


def get_section_product_ids(section_id, db=None):
    if db is None:
        db = get_database_db()
    rows = db.execute(
        "SELECT product_id FROM homepage_section_products WHERE section_id = ? ORDER BY position ASC",
        (section_id,),
    ).fetchall()
    return [row["product_id"] for row in rows]
