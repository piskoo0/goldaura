import os
import tempfile
import app as app_module
from services.auth_service import register_user

fd, db_path = tempfile.mkstemp(suffix='.db')
os.close(fd)
app_module.DB_PATH = db_path
with app_module.app.app_context():
    app_module.init_db()

client = app_module.app.test_client()
with app_module.app.app_context():
    uid = register_user('fixtureadmin','fixtureadmin@example.com','StrongPass1!','Fixture Admin','',is_verified=True)
    app_module.get_db().execute('UPDATE users SET role=?, is_admin=1 WHERE id=?', ('administrator', uid))
    app_module.get_db().commit()
with client.session_transaction() as sess:
    sess['user_id'] = uid
with app_module.app.app_context():
    db = app_module.get_db()
    db.execute("INSERT INTO homepage_sections(slug,title,subtitle,sort_order,max_products) VALUES (?,?,?,?,?)", ('test-section','Test','',0,10))
    section_id = db.execute("SELECT last_insert_rowid() AS id").fetchone()[0]
    product = db.execute("SELECT id FROM products LIMIT 1").fetchone()
    pid = product['id']
    print('section_id', section_id, 'pid', pid)
rv = client.post('/admin/homepage/action', json={'action':'add_product','section_id':section_id,'product_id':pid})
print('status', rv.status_code)
print(rv.get_data(as_text=True))
