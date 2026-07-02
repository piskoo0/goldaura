import sys
import os
# Ensure app package is importable when running from tools/
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
APP_DIR = os.path.join(PROJECT_ROOT, 'goldaura-python')
if APP_DIR not in sys.path:
    sys.path.insert(0, APP_DIR)
from app import app, get_settings, get_serializer
from services.email_service import get_smtp_settings, send_smtp_message
from flask import url_for

with app.app_context():
    settings = get_settings()
    cfg = get_smtp_settings(get_settings)
    print("[test_email] Settings from DB/get_settings():")
    for k in sorted(settings.keys()):
        if k.lower().startswith('smtp') or 'mail' in k or 'shop_email' in k:
            print(f"  {k}: {settings[k]}")
    print('\n[test_email] Effective SMTP config:')
    print(cfg)

    to_email = 'admin@goldaura.ma'
    token = get_serializer().dumps({'user_id': 'test-admin'})
    # Build a simple verification path (no SERVER_NAME required)
    verification_url = f"/verify-email/{token}"
    print('\n[test_email] Sending test verification email to', to_email)
    success, error = send_smtp_message({**cfg, 'from_name': 'GOLD Aura', 'from_email': cfg.get('from_email')}, to_email, 'Test Verification Email', f'Test verification URL: {verification_url}')
    print('[test_email] send_smtp_message returned:', success, error)
    if not success:
        print('ERROR DETAILS:\n', error)
    else:
        print('Test email sent successfully')
