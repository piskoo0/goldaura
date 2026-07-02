from database.db import get_db


def get_categories():
    return get_db().execute(
        """
        SELECT c.*, (
            SELECT COUNT(*) FROM products p WHERE p.category_id = c.id
        ) AS product_count
        FROM categories c
        ORDER BY c.name COLLATE NOCASE
        """
    ).fetchall()


def create_category(name):
    db = get_db()
    cursor = db.execute("INSERT INTO categories(name) VALUES (?)", (name,))
    db.commit()
    return cursor.lastrowid
