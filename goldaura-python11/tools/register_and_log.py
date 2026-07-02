import os, sys, uuid, time
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
APP_DIR = os.path.join(PROJECT_ROOT, 'goldaura-python')
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)
from app import app, get_db, get_serializer
from services.email_service import get_smtp_settings

unique = uuid.uuid4().hex[:8]
username = f"regtest_{unique}"
email = f"regtest_{unique}@example.com"
password = "StrongPass1!"
print('Using username, email:', username, email)
with app.app_context():
    client = app.test_client()
    data = {'username': username, 'full_name': 'Register Test', 'email': email, 'password': password}
    resp = client.post('/register', data=data, follow_redirects=True)
    print('Response status:', resp.status_code)
    body = resp.get_data(as_text=True)
    print('\nResponse body (first 2000 chars):\n')
    print(body[:2000])
    # Check for flash messages by searching body
    if 'Impossible d\'envoyer' in body or 'Impossible' in body:
        print('\nFound send error message in response body')
    if 'Vérifiez votre email' in body:
        print('\nFound verification pending message in response body')
    # Check DB for inserted user
    row = get_db().execute('SELECT id, email_verification_token, email_verification_sent_at, is_verified FROM users WHERE email=?', (email,)).fetchone()
    print('\nDB row for new user:', dict(row) if row else None)
    if row and row['email_verification_token']:
        token = row['email_verification_token']
        print('Stored token length:', len(token))
        try:
            payload = get_serializer().loads(token)
            print('Serializer loads token payload:', payload)
        except Exception as e:
            import traceback
            print('Token loads error:\n', traceback.format_exc())
