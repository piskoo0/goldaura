from database.db import init_db, get_db_path
import sqlite3
init_db()
db = sqlite3.connect(get_db_path())
roles = [row[0] for row in db.execute('SELECT DISTINCT role FROM users').fetchall()]
print('roles=', roles)
orders = db.execute('SELECT id, user_id, status FROM orders ORDER BY id LIMIT 5').fetchall()
print('orders sample=', orders)
db.close()