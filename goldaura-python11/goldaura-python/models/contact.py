from database.db import get_db


def create_message(name, email, message):
    db = get_db()
    db.execute('INSERT INTO messages(name,email,message) VALUES (?,?,?)', (name, email, message))
    db.commit()
    return True
