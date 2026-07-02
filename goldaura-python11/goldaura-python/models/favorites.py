from database.db import get_db


def get_favorites(user_id):
    return get_db().execute(
        'SELECT p.* FROM favorites f JOIN products p ON p.id=f.product_id WHERE f.user_id=?',
        (user_id,),
    ).fetchall()


def toggle_favorite(user_id, product_id):
    db = get_db()
    exists = db.execute('SELECT 1 FROM favorites WHERE user_id=? AND product_id=?', (user_id, product_id)).fetchone()
    if exists:
        db.execute('DELETE FROM favorites WHERE user_id=? AND product_id=?', (user_id, product_id))
    else:
        db.execute('INSERT INTO favorites(user_id,product_id) VALUES (?,?)', (user_id, product_id))
    db.commit()
    return not bool(exists)
