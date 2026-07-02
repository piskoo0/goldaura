import hashlib
import hmac
import re
import urllib.error
import urllib.request
import urllib.parse
from datetime import datetime, timedelta
from flask import session
from werkzeug.security import generate_password_hash, check_password_hash
from database.db import get_db
from models.user import get_user_by_email, get_user_by_username, update_user_password_reset, clear_password_reset_token

DISPOSABLE_EMAIL_DOMAINS = {
    "mailinator.com",
    "tempmail.com",
    "10minutemail.com",
    "guerrillamail.com",
}


def authenticate_user(username, password):
    """
    Authenticate a user with detailed status information.
    
    Returns:
    - On success: {'status': 'success', 'user': user_dict}
    - On failure: {'status': 'error_type', 'message': 'message', 'user': user_dict (if applicable)}
    
    Status values:
    - 'success': Authentication successful
    - 'invalid_credentials': Username not found or password incorrect
    - 'not_verified': Email not verified
    - 'account_inactive': Account is inactive
    - 'account_locked': Account is locked (future feature)
    """
    # Try to find user by username
    user = get_user_by_username(username)
    
    if not user:
        # Username not found
        return {'status': 'invalid_credentials', 'message': 'Nom d\'utilisateur ou mot de passe incorrect.'}
    
    # Check if password is correct
    if not check_password_hash(_get_user_value(user, 'password_hash'), password):
        return {'status': 'invalid_credentials', 'message': 'Nom d\'utilisateur ou mot de passe incorrect.'}
    
    # Check if account is inactive
    if _get_user_value(user, 'is_active') != 1:
        return {
            'status': 'account_inactive',
            'message': 'Votre compte est désactivé. Contactez l\'administrateur.',
            'user': user
        }
    
    # No email verification required — allow login immediately
    
    # All checks passed - authentication successful
    session['user_id'] = user['id']
    db = get_db()
    db.execute('UPDATE users SET last_login=? WHERE id=?', (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), _get_user_value(user, 'id')))
    db.commit()
    
    return {'status': 'success', 'user': user}


def validate_password(password):
    if len(password) < 8:
        return False, "Le mot de passe doit contenir au moins 8 caractères, une majuscule, une minuscule, un chiffre et un caractère spécial."
    if not re.search(r"[A-Z]", password):
        return False, "Le mot de passe doit contenir au moins une lettre majuscule."
    if not re.search(r"[a-z]", password):
        return False, "Le mot de passe doit contenir au moins une lettre minuscule."
    if not re.search(r"\d", password):
        return False, "Le mot de passe doit contenir au moins un chiffre."
    if not re.search(r"[^A-Za-z0-9]", password):
        return False, "Le mot de passe doit contenir au moins un caractère spécial."
    return True, ""


def is_disposable_email(email):
    if not email:
        return False
    domain = email.split('@')[-1].lower()
    return domain in DISPOSABLE_EMAIL_DOMAINS


def is_password_compromised(password):
    if not isinstance(password, str) or not password:
        print('[auth_service.is_password_compromised] invalid password input')
        return False

    sha1 = hashlib.sha1(password.encode("utf-8")).hexdigest().upper()
    prefix = sha1[:5]
    suffix = sha1[5:]
    url = f"https://api.pwnedpasswords.com/range/{prefix}"
    print('[auth_service.is_password_compromised] checking password breach prefix=', prefix)

    try:
        req = urllib.request.Request(url, headers={"Add-Padding": "true"})
        with urllib.request.urlopen(req, timeout=5) as response:
            status = getattr(response, 'status', None)
            if status is not None and status != 200:
                print('[auth_service.is_password_compromised] API returned status', status, 'for prefix', prefix)
                return False
            body = response.read().decode("utf-8", errors="replace")
            print('[auth_service.is_password_compromised] API response length=', len(body), 'for prefix=', prefix)
    except urllib.error.HTTPError as exc:
        print('[auth_service.is_password_compromised] HTTP error:', exc.code, exc.reason, 'for prefix', prefix)
        return False
    except urllib.error.URLError as exc:
        print('[auth_service.is_password_compromised] URL error:', exc.reason, 'for prefix', prefix)
        return False
    except Exception as exc:
        print('[auth_service.is_password_compromised] unexpected error:', type(exc).__name__, exc, 'for prefix', prefix)
        return False

    for line in body.splitlines():
        line = line.strip()
        if not line:
            continue
        if ':' not in line:
            print('[auth_service.is_password_compromised] skipping malformed line:', repr(line))
            continue
        hash_suffix, count_str = line.split(":", 1)
        if hash_suffix.upper() != suffix:
            continue
        try:
            count = int(count_str.strip())
        except ValueError:
            print('[auth_service.is_password_compromised] invalid count for line:', repr(line))
            return False
        print('[auth_service.is_password_compromised] password compromised count=', count, 'prefix=', prefix)
        return True

    print('[auth_service.is_password_compromised] password not found compromised prefix=', prefix)
    return False


def register_user(username, email, password, full_name='', phone='', is_verified=False):
    db = get_db()
    cur = db.execute(
        'INSERT INTO users(username,email,password_hash,full_name,phone,is_verified) VALUES (?,?,?,?,?,?)',
        (username, email, generate_password_hash(password), full_name, phone, 1 if is_verified else 0),
    )
    db.commit()
    return cur.lastrowid


def subscribe_newsletter(email):
    db = get_db()
    db.execute('INSERT OR IGNORE INTO newsletter_subscribers (email) VALUES (?)', (email,))
    db.commit()
    return True


def get_password_reset_token_hash(token):
    return hashlib.sha256(token.encode('utf-8')).hexdigest()


def _get_user_value(user, key):
    if hasattr(user, 'get'):
        return user.get(key)
    if hasattr(user, '__getitem__'):
        return user[key]
    return None


def request_password_reset(user, token):
    token_hash = get_password_reset_token_hash(token)
    update_user_password_reset(_get_user_value(user, 'id'), token_hash, datetime.utcnow().isoformat())
    return True


# Email verification removed: tokens and verification flows are no longer used.


def is_password_reset_token_valid(user, token):
    if not user:
        return False
    saved_hash = _get_user_value(user, 'password_reset_token')
    if not saved_hash:
        return False
    if not hmac.compare_digest(saved_hash, get_password_reset_token_hash(token)):
        return False
    sent_at = _get_user_value(user, 'password_reset_sent_at')
    if not sent_at:
        return False
    try:
        sent_dt = datetime.fromisoformat(sent_at)
    except ValueError:
        return False
    if datetime.utcnow() - sent_dt > timedelta(hours=1):
        return False
    return True


def reset_password(user_id, password):
    db = get_db()
    db.execute(
        'UPDATE users SET password_hash=?, password_reset_token=NULL, password_reset_sent_at=NULL WHERE id=?',
        (generate_password_hash(password), user_id),
    )
    db.commit()
    return True


def mark_email_verified(user_id):
    db = get_db()
    db.execute(
        'UPDATE users SET is_verified=1 WHERE id=?',
        (user_id,),
    )
    db.commit()
    return True
