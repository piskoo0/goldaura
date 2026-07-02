from database.db import get_db


def get_user(user_id):
    return get_db().execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()


def get_user_by_email(email):
    return get_db().execute("SELECT * FROM users WHERE email=? COLLATE NOCASE", (email,)).fetchone()


def get_user_by_username(username):
    if not username:
        return None
    user = get_db().execute("SELECT * FROM users WHERE username=? COLLATE NOCASE", (username,)).fetchone()
    if user:
        return user
    return get_db().execute("SELECT * FROM users WHERE email=? COLLATE NOCASE", (username,)).fetchone()


def update_user_password_reset(user_id, token_hash, sent_at):
    db = get_db()
    db.execute(
        "UPDATE users SET password_reset_token=?, password_reset_sent_at=? WHERE id=?",
        (token_hash, sent_at, user_id),
    )
    db.commit()
    return True


def clear_password_reset_token(user_id):
    db = get_db()
    db.execute(
        "UPDATE users SET password_reset_token=NULL, password_reset_sent_at=NULL WHERE id=?",
        (user_id,),
    )
    db.commit()
    return True
