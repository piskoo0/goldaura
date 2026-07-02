import os, sys, tempfile
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
APP_DIR = os.path.join(PROJECT_ROOT, 'goldaura-python')
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)

from app import app, get_db, get_serializer
from database.db import get_db_path
from services.email_service import get_smtp_settings

# Use a test DB file to avoid clobbering current DB
from database.db import DB_PATH

# Ensure using app context
with app.app_context():
    client = app.test_client()
    email = f"diag+test@example.com"
    data = {
        'username': 'diagtestuser',
        'full_name': 'Diag Test',
        'email': email,
        'password': 'StrongPass1!'
    }
    print('[simulate_register] Posting /register')
    resp = client.post('/register', data=data, follow_redirects=True)
    print('[simulate_register] Response status:', resp.status_code)
    body = resp.get_data(as_text=True)
    print('[simulate_register] Response body snippet:', body[:400])
    print('[simulate_register] DB_PATH used:', get_db_path())
    rows = get_db().execute('SELECT id, username, email, is_verified FROM users').fetchall()
    print('[simulate_register] All users in DB:')
    for r in rows:
        print('  ', dict(r))
    # Check DB for user and token
    row = get_db().execute('SELECT id, email_verification_token, email_verification_sent_at, is_verified FROM users WHERE email=?', (email,)).fetchone()
    print('[simulate_register] DB row for new user:', dict(row) if row else None)
    if row and row['email_verification_token']:
        try:
            token = row['email_verification_token']
            print('[simulate_register] Token stored in DB:', token)
            # Validate token via serializer loads
            payload = get_serializer().loads(token)
            print('[simulate_register] Token payload:', payload)
        except Exception as e:
            import traceback
            print('[simulate_register] Token parse error:', traceback.format_exc())
