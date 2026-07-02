import os, sys
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
APP_DIR = os.path.join(PROJECT_ROOT, 'goldaura-python')
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)
from app import app
with app.app_context():
    client = app.test_client()
    data = {'username':'diagtestuser','full_name':'Diag Test','email':'diag+test@example.com','password':'StrongPass1!'}
    resp = client.post('/register', data=data, follow_redirects=True)
    print(resp.status_code)
    body = resp.get_data(as_text=True)
    print('\n----BODY START----\n')
    print(body)
    print('\n----BODY END----')
