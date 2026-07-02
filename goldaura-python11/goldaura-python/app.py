"""
GOLD Aura - Flask e-commerce (simple Python/HTML/CSS version)
Run: pip install -r requirements.txt && python app.py
"""
import os, re, sqlite3, smtplib, ssl, csv, io, shutil, tempfile, hashlib, hmac, json
from datetime import datetime, timedelta
from functools import wraps
from types import MethodType
from urllib.parse import urlparse
from flask import (Flask, render_template, request, redirect, url_for,
                   session, flash, abort, g, jsonify, send_file, make_response)
from werkzeug.routing import BuildError

from config import (
    SECRET_KEY,
    UPLOADS_DIR,
    MEDIA_UPLOADS_DIR,
    ALLOWED_IMAGE_EXTENSIONS,
    ALLOWED_VIDEO_EXTENSIONS,
    MAX_IMAGE_SIZE,
    MAX_MEDIA_SIZE,
)
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
# phonenumbers is optional; app should still run without it.
try:
    import phonenumbers
    PHONENUMBERS_AVAILABLE = True
except ImportError:
    phonenumbers = None
    PHONENUMBERS_AVAILABLE = False

try:
    import stripe  # optional
except ImportError:
    stripe = None

APP_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)
app.config['MISSING_PDF_DEPENDENCIES'] = []

try:
    import reportlab
except ImportError:
    app.config['MISSING_PDF_DEPENDENCIES'].append('reportlab')

try:
    from PIL import Image
except ImportError:
    app.config['MISSING_PDF_DEPENDENCIES'].append('Pillow')

if app.config['MISSING_PDF_DEPENDENCIES']:
    missing_names = ', '.join(app.config['MISSING_PDF_DEPENDENCIES'])
    msg = f"Missing required package(s) for PDF generation: {missing_names}. Install {missing_names}."
    print(msg)
    app.logger.warning(msg)

import sys
sys.modules.setdefault("app", sys.modules[__name__])
app.secret_key = SECRET_KEY

from services.page_builder_service import (
    get_page_runtime_context,
    render_page_sections_html,
    sync_page_registry,
)


# Make MAX_IMAGE_SIZE available to all templates and provide a human-readable dimension string.
@app.context_processor
def inject_image_constants():
    try:
        display = "2000 × 2000 px"
        return {
            'MAX_IMAGE_SIZE': MAX_IMAGE_SIZE,
            'MAX_IMAGE_DIMENSIONS': display,
            'MAX_IMAGE_SIZE_DISPLAY': display,
        }
    except Exception:
        return {}

# Compatibility for existing templates and route helpers that use bare endpoint names.
_original_url_for = app.url_for

def _compat_url_for(self, endpoint, **values):
    try:
        return _original_url_for(endpoint, **values)
    except BuildError:
        if '.' in endpoint:
            raise
        for blueprint_name in ('main', 'auth', 'shop', 'admin'):
            try:
                return _original_url_for(f"{blueprint_name}.{endpoint}", **values)
            except BuildError:
                continue
        raise

app.url_for = MethodType(_compat_url_for, app)
app.jinja_env.globals['url_for'] = app.url_for

from database.db import DB_PATH, get_db, close_db, init_db
from extensions import init_extensions
init_extensions(app)
app.teardown_appcontext(close_db)

STRIPE_PUBLIC = os.environ.get("STRIPE_PUBLIC_KEY", "")
STRIPE_SECRET = os.environ.get("STRIPE_SECRET_KEY", "")
if stripe and STRIPE_SECRET:
    stripe.api_key = STRIPE_SECRET

# ---------- Database ----------
PRODUCTS_SEED = [
    ("aurora-tote",      "Aurora Tote",        "sacs", 129, 149, "bag-1.jpg",
     "Sac cabas en cuir grainé, finitions dorées. Pièce signature de la maison."),
    ("eclat-shoulder",   "Éclat Shoulder",     "sacs", 149, 179, "bag-2.jpg",
     "Sac porté épaule, cuir lisse et chaîne dorée."),
    ("nuit-clutch",      "Nuit Clutch",        "sacs",  89, 99, "bag-3.jpg",
     "Pochette de soirée en cuir verni noir."),
    ("solaire-hobo",     "Solaire Hobo",       "sacs", 139, 159, "bag-4.jpg",
     "Hobo souple, cuir nappa, doublure suédée."),
    ("celeste-mini",     "Céleste Mini",       "sacs",  99, 119, "bag-5.jpg",
     "Mini sac iconique, bandoulière chaîne or."),
    ("royal-bucket",     "Royal Bucket",       "sacs", 119, 139, "bag-6.jpg",
     "Sac seau, cordon coulissant doré."),
    ("porte-cles-coeur", "Porte-clés Cœur Doré",     "accessoires", 79, 99, "accessory-heart.jpg",
     "Porte-clés en forme de cœur, métal doré poli."),
    ("porte-cles-carre", "Porte-clés Carré Élégance", "accessoires", 69, 79, "accessory-square.jpg",
     "Porte-clés carré, finition or brossé."),
]


# ---------- Helpers ----------
ROLE_CUSTOMER = "customer"
ROLE_ADMINISTRATOR = "administrator"
ROLE_CEO = "ceo"
ROLE_SUPER_CEO = "super_ceo"
ROLE_HIERARCHY = {
    ROLE_CUSTOMER: 0,
    ROLE_ADMINISTRATOR: 1,
    ROLE_CEO: 2,
    ROLE_SUPER_CEO: 3,
}

STATUS_OPTIONS = [
    "pending",
    "processing",
    "shipped",
    "delivered",
    "cancelled",
    "refunded",
]
# Payment status values (separate from order status)
# 'cod_awaiting' represents "Cash on Delivery (Awaiting Payment)"
PAYMENT_STATUS_OPTIONS = ["pending", "paid", "failed", "refunded", "cod_awaiting"]
PAYMENT_METHOD_OPTIONS = [
    "Carte",
    "Paiement à la livraison",
    "Virement bancaire",
]


def current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    row = get_db().execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    return dict(row) if row is not None else None


def normalize_payment_status_value(raw_status):
    if raw_status is None:
        return "pending"
    if not isinstance(raw_status, str):
        raw_status = str(raw_status)
    status_text = raw_status.strip().lower()
    if status_text in PAYMENT_STATUS_OPTIONS:
        return status_text
    return "pending"


def normalize_payment_method_value(raw_method):
    if raw_method is None:
        return "Carte"
    method_text = str(raw_method).strip().lower()
    if method_text in {"carte", "carte bancaire", "card", "credit card", "stripe", "paypal"}:
        return "Carte"
    if method_text in {"paiement à la livraison", "cash on delivery", "cash-on-delivery", "livraison"}:
        return "Paiement à la livraison"
    if method_text in {"virement bancaire", "virement", "bank transfer", "transfer"}:
        return "Virement bancaire"
    return "Carte"


def get_payment_status_for_method(payment_method):
    normalized_method = normalize_payment_method_value(payment_method)
    if normalized_method == "Paiement à la livraison":
        return "cod_awaiting"
    if normalized_method == "Virement bancaire":
        return "pending"
    return "paid"


def normalize_existing_payment_methods(db=None):
    if db is None:
        db = get_db()
    db.execute(
        "UPDATE orders SET payment_method='Carte' WHERE payment_method IS NOT NULL AND LOWER(TRIM(payment_method)) IN ('stripe','paypal','carte bancaire','card','credit card')"
    )
    db.execute(
        "UPDATE orders SET payment_method='Paiement à la livraison' WHERE payment_method IS NOT NULL AND LOWER(TRIM(payment_method)) IN ('paiement à la livraison','cash on delivery','cash-on-delivery','livraison')"
    )
    db.execute(
        "UPDATE orders SET payment_method='Virement bancaire' WHERE payment_method IS NOT NULL AND LOWER(TRIM(payment_method)) IN ('virement bancaire','virement','bank transfer','transfer')"
    )
    db.execute(
        "UPDATE orders SET payment_method='Carte' WHERE payment_method IS NULL OR TRIM(payment_method)=''"
    )
    return True


def normalize_role_value(raw_role):
    if raw_role is None:
        return ROLE_CUSTOMER
    if not isinstance(raw_role, str):
        raw_role = str(raw_role)
    role_text = raw_role.strip()
    if not role_text:
        return ROLE_CUSTOMER
    normalized = role_text.lower()
    if normalized in {"ceo", "\u00e9co"}:
        return ROLE_CEO
    if normalized in {"administrator", "administrateur"}:
        return ROLE_ADMINISTRATOR
    if normalized in {"customer", "client"}:
        return ROLE_CUSTOMER
    if normalized == "super_ceo":
        return ROLE_SUPER_CEO
    return role_text


def get_user_role(user):
    if not user:
        return ROLE_CUSTOMER
    if hasattr(user, "keys") and "role" in user.keys() and user["role"]:
        return str(user["role"])
    if hasattr(user, "keys") and user.get("is_admin"):
        return ROLE_ADMINISTRATOR
    return ROLE_CUSTOMER


def is_super_ceo(user):
    return is_permanent_ceo(user) or get_user_role(user) == ROLE_SUPER_CEO


def is_permanent_ceo(user):
    if not user:
        return False
    username = None
    if hasattr(user, "get"):
        username = user.get("username")
    elif hasattr(user, "keys"):
        username = user["username"] if "username" in user.keys() else None
    return str(username or "").strip().lower() == "goldaura"


def is_ceo(user):
    return get_user_role(user) in {ROLE_CEO, ROLE_SUPER_CEO}


def is_administrator(user):
    return get_user_role(user) == ROLE_ADMINISTRATOR


def is_customer(user):
    return get_user_role(user) == ROLE_CUSTOMER


def is_admin_user(user):
    return get_user_role(user) in {ROLE_ADMINISTRATOR, ROLE_CEO, ROLE_SUPER_CEO}


def can_assign_role(actor, target_role):
    if not actor:
        return False
    if target_role not in ROLE_HIERARCHY:
        return False
    if target_role in {ROLE_CEO, ROLE_SUPER_CEO} and not is_permanent_ceo(actor):
        return False
    if is_super_ceo(actor):
        return target_role in {ROLE_CUSTOMER, ROLE_ADMINISTRATOR, ROLE_CEO}
    if is_ceo(actor):
        return target_role in {ROLE_CUSTOMER, ROLE_ADMINISTRATOR}
    return False


def can_change_user_role(actor, target_user, new_role):
    if not actor or not target_user:
        return False
    if new_role not in ROLE_HIERARCHY:
        return False
    if target_user and is_permanent_ceo(target_user) and not is_permanent_ceo(actor):
        return False
    if new_role in {ROLE_CEO, ROLE_SUPER_CEO} and not is_permanent_ceo(actor):
        return False
    if is_super_ceo(actor):
        if new_role == ROLE_SUPER_CEO and not is_super_ceo(target_user):
            return False
        return True
    if is_ceo(actor):
        if get_user_role(target_user) in {ROLE_CEO, ROLE_SUPER_CEO}:
            return False
        return new_role in {ROLE_CUSTOMER, ROLE_ADMINISTRATOR}
    return False


def can_manage_user(actor, target_user):
    if not actor or not target_user:
        return False
    if is_super_ceo(actor):
        return True
    if is_ceo(actor):
        return get_user_role(target_user) not in {ROLE_CEO, ROLE_SUPER_CEO}
    return False


def log_audit(actor, target_user, old_role, new_role, action, ip_address=None):
    db = get_db()
    entity_id = target_user["id"] if target_user else None
    details = None
    try:
        details = json.dumps({"old_role": old_role, "new_role": new_role})
    except Exception:
        details = f"{old_role} -> {new_role}"
    db.execute(
        "INSERT INTO audit_logs(actor_id, actor_username, target_id, target_username, old_role, new_role, action, entity, entity_id, details, ip_address, user_agent, request_url, severity) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (
            actor["id"] if actor else None,
            actor["username"] if actor else None,
            target_user["id"] if target_user else None,
            target_user["username"] if target_user else None,
            old_role,
            new_role,
            action,
            "user",
            entity_id,
            details,
            ip_address,
            None,
            None,
            "info",
        ),
    )
    db.commit()


def role_required(*allowed_roles):
    def decorator(f):
        @wraps(f)
        def wrap(*a, **kw):
            u = current_user()
            if not u:
                flash("Veuillez vous connecter.", "info")
                return redirect(url_for("login", next=request.path))
            if get_user_role(u) not in set(allowed_roles):
                abort(403)
            return f(*a, **kw)
        return wrap
    return decorator


def super_ceo_required(f):
    @wraps(f)
    def wrap(*a, **kw):
        u = current_user()
        if not u:
            flash("Veuillez vous connecter.", "info")
            return redirect(url_for("login", next=request.path))
        if not is_super_ceo(u):
            abort(403)
        return f(*a, **kw)
    return wrap


def login_required(f):
    @wraps(f)
    def wrap(*a, **kw):
        if not session.get("user_id"):
            flash("Veuillez vous connecter.", "info")
            return redirect(url_for("login", next=request.path))
        return f(*a, **kw)
    return wrap


def admin_required(f):
    @wraps(f)
    def wrap(*a, **kw):
        u = current_user()
        if not u or not is_admin_user(u):
            abort(403)
        return f(*a, **kw)
    return wrap


def ceo_required(f):
    @wraps(f)
    def wrap(*a, **kw):
        u = current_user()
        if not u:
            flash("Veuillez vous connecter.", "info")
            return redirect(url_for("login", next=request.path))
        if not is_admin_user(u):
            abort(403)
        if not is_ceo(u):
            flash("You do not have permission to access this page.", "error")
            return redirect(url_for("admin_dashboard"))
        return f(*a, **kw)
    return wrap


def get_serializer():
    return URLSafeTimedSerializer(app.secret_key, salt="password-reset-salt")


def get_password_reset_token_hash(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def is_password_reset_token_valid(user, token):
    if not user:
        return False
    saved_hash = user["password_reset_token"]
    if not saved_hash:
        return False
    if not hmac.compare_digest(saved_hash, get_password_reset_token_hash(token)):
        return False
    sent_at = user["password_reset_sent_at"]
    if not sent_at:
        return False
    try:
        sent_dt = datetime.fromisoformat(sent_at)
    except ValueError:
        return False
    if datetime.utcnow() - sent_dt > timedelta(hours=1):
        return False
    return True


def clear_password_reset_token(user_id):
    db = get_db()
    db.execute(
        "UPDATE users SET password_reset_token=NULL, password_reset_sent_at=NULL WHERE id=?",
        (user_id,),
    )
    db.commit()


def get_user_by_email(email):
    return get_db().execute(
        "SELECT * FROM users WHERE email=? COLLATE NOCASE",
        (email,),
    ).fetchone()


def get_user_by_username(username):
    if not username:
        return None
    user = get_db().execute(
        "SELECT * FROM users WHERE username=? COLLATE NOCASE",
        (username,),
    ).fetchone()
    if user:
        return user
    return get_db().execute(
        "SELECT * FROM users WHERE email=? COLLATE NOCASE",
        (username,),
    ).fetchone()


from services.product_service import (
    get_categories,
    get_homepage_sections,
    get_homepage_section_product_ids,
    get_homepage_section,
    get_section_product_ids,
)
from services.home_service import get_about_page, get_home_hero


def is_admin_user(user):
    if not user:
        return False
    return get_user_role(user) in {ROLE_ADMINISTRATOR, ROLE_CEO, ROLE_SUPER_CEO}


def is_ceo(user):
    if not user:
        return False
    return get_user_role(user) in {ROLE_CEO, ROLE_SUPER_CEO}


def get_safe_redirect_target(user, next_url=None):
    if is_ceo(user):
        if next_url and next_url.startswith("/admin"):
            return next_url
        return url_for("admin_dashboard")
    if is_admin_user(user):
        if next_url and next_url.startswith("/admin") and not next_url.startswith("/admin/users") and not next_url.startswith("/admin/settings"):
            return next_url
        return url_for("admin_dashboard")
    return url_for("account")


def get_category_name_for_row(row):
    if row and "category_name" in row.keys() and row["category_name"]:
        return row["category_name"]
    if row and "category" in row.keys() and row["category"]:
        return row["category"]
    return "Sans catégorie"


from services.upload_service import allowed_image_file, allowed_file, ensure_dir, ensure_uploads_dir, save_media_upload
from utils.common import (
    build_csv_response,
    coerce_bool,
    coerce_int,
    copy_or_create_category,
    format_moroccan_phone,
    get_cart,
    import_products_csv,
    normalize_phone_value,
    normalize_postal_code,
    safe_upload,
    slugify,
)


YOUTUBE_REGEXES = [
    re.compile(r"(?:https?:\\/\\/)?(?:www\\.)?youtube\\.com\\/watch\\?v=([a-zA-Z0-9_-]{6,})"),
    re.compile(r"(?:https?:\\/\\/)?(?:www\\.)?youtube\\.com\\/embed\\/([a-zA-Z0-9_-]{6,})"),
    re.compile(r"(?:https?:\\/\\/)?youtu\\.be\\/([a-zA-Z0-9_-]{6,})"),
]


def extract_youtube_id(url):
    if not url:
        return None
    for rx in YOUTUBE_REGEXES:
        m = rx.search(url)
        if m:
            return m.group(1)
    # Try query param fallback
    try:
        p = urlparse(url)
        q = p.query
        for part in q.split('&'):
            if part.startswith('v='):
                return part.split('=', 1)[1]
    except Exception:
        pass
    return None


def get_media_type(url):
    """Detect media type from a URL or path.

    Returns: 'youtube', 'video', or 'image'. If unknown, defaults to 'image'.
    """
    if not url:
        return 'image'
    l = url.lower()
    # YouTube detection
    if 'youtube.com' in l or 'youtu.be' in l:
        return 'youtube'
    # check file extension for video
    for ext in ALLOWED_VIDEO_EXTENSIONS:
        if l.endswith('.' + ext):
            return 'video'
    # check image extensions
    for ext in ALLOWED_IMAGE_EXTENSIONS:
        if l.endswith('.' + ext):
            return 'image'
    # fallback: if contains 'video' or typical video path segments
    if any(part in l for part in ('/videos/', '/video/', 'cdn.video', 'media/')):
        return 'video'
    return 'image'


DEFAULT_PLACEHOLDER_IMAGE = 'img/logo-goldaura.png'
DEFAULT_AVATAR_IMAGE = 'img/avatar-default.svg'
PROFILE_IMAGE_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.webp']


def resolve_static_image_filename(image_value, placeholder=DEFAULT_PLACEHOLDER_IMAGE):
    if not image_value or not isinstance(image_value, str):
        return placeholder
    path = os.path.normpath(image_value.strip().replace('\\', '/')).replace('\\', '/').strip()
    if not path or path == '.':
        return placeholder
    if path.startswith(('http://', 'https://')):
        return path
    if path.startswith('../') or path.startswith('..' + os.sep) or path == '..':
        return placeholder

    while path.startswith('/'):
        path = path[1:]
    while path.lower().startswith('static/'):
        path = path[7:]

    candidates = []
    if path.startswith(('img/', 'uploads/', 'images/')):
        candidates.append(path)
    else:
        candidates.extend([
            f'img/{path}',
            f'uploads/products/{path}',
            f'uploads/{path}',
            path,
        ])

    basename = os.path.basename(path)
    if basename and basename not in candidates:
        candidates.extend([
            f'img/{basename}',
            f'uploads/products/{basename}',
            f'uploads/{basename}',
        ])

    for candidate in candidates:
        candidate_path = os.path.join(app.static_folder or '', candidate)
        if os.path.isfile(candidate_path):
            return candidate
    return placeholder


def product_image_url(image_value):
    resolved = resolve_static_image_filename(image_value)
    if resolved.startswith(('http://', 'https://')):
        return resolved
    return url_for('static', filename=resolved)


# expose helpers to Jinja templates
app.add_template_global(get_media_type, name='get_media_type')
app.add_template_global(extract_youtube_id, name='extract_youtube_id')
app.add_template_global(product_image_url, name='product_image_url')

def _resolve_profile_image_filename(username, placeholder=DEFAULT_AVATAR_IMAGE):
    if not username or not isinstance(username, str):
        return placeholder
    username = secure_filename(username.strip())
    if not username:
        return placeholder
    candidates = [f'uploads/profiles/{username}{ext}' for ext in PROFILE_IMAGE_EXTENSIONS]
    for candidate in candidates:
        candidate_path = os.path.join(app.static_folder or '', candidate)
        if os.path.isfile(candidate_path):
            return candidate
    return placeholder


def profile_image_exists(username):
    return _resolve_profile_image_filename(username) != DEFAULT_AVATAR_IMAGE


def profile_image_url(username):
    resolved = _resolve_profile_image_filename(username)
    return url_for('static', filename=resolved)

app.add_template_global(profile_image_exists, name='profile_image_exists')
app.add_template_global(profile_image_url, name='profile_image_url')

from services.email_service import get_smtp_settings, send_password_reset_email, send_smtp_message

def _coerce_bool(value, default=False):
    return coerce_bool(value, default)


def _coerce_int(value, default=0):
    return coerce_int(value, default)


def _is_valid_url(value):
    if not value or not isinstance(value, str):
        return False
    parsed = urlparse(value.strip())
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


def _generate_csv_response(filename, header, rows):
    return build_csv_response(filename, header, rows)


def _download_database_backup():
    if not os.path.isfile(DB_PATH):
        return None
    timestamp = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
    return send_file(
        DB_PATH,
        as_attachment=True,
        download_name=f"goldaura-backup-{timestamp}.db",
        mimetype="application/x-sqlite3",
    )


def _restore_database_backup(upload):
    if not upload or not upload.filename:
        raise ValueError("Aucun fichier de sauvegarde fourni.")
    filename = secure_filename(upload.filename)
    if not filename.lower().endswith(".db"):
        raise ValueError("Le fichier de restauration doit être une base de données .db valide.")
    tmp_path = os.path.join(tempfile.gettempdir(), f"goldaura_restore_{datetime.utcnow().timestamp()}.db")
    upload.save(tmp_path)
    if os.path.getsize(tmp_path) == 0:
        os.remove(tmp_path)
        raise ValueError("Le fichier de sauvegarde est vide.")
    if "db" in g:
        try:
            g.db.close()
        except Exception:
            pass
        g.pop("db", None)
    shutil.copyfile(tmp_path, DB_PATH)
    os.remove(tmp_path)


def _copy_or_create_category(db, category_name):
    return copy_or_create_category(db, category_name)


def _import_products_csv(upload):
    return import_products_csv(upload)


def _export_products_csv():
    db = get_db()
    rows = db.execute("SELECT slug, name, category, price_eur, old_price_eur, stock, image, description FROM products ORDER BY id").fetchall()
    header = ["slug", "name", "category", "price_eur", "old_price_eur", "stock", "image", "description"]
    return _generate_csv_response("products-export.csv", header, [
        [r["slug"], r["name"], r["category"], r["price_eur"], r["old_price_eur"], r["stock"], r["image"], r["description"]]
        for r in rows
    ])


def _export_customers_csv():
    db = get_db()
    rows = db.execute("SELECT email, username, full_name, phone, role, is_admin, is_active, created_at FROM users ORDER BY id").fetchall()
    header = ["email", "username", "full_name", "phone", "role", "is_admin", "is_active", "created_at"]
    return _generate_csv_response("customers-export.csv", header, [
        [r["email"], r["username"], r["full_name"], r["phone"], r["role"], r["is_admin"], r["is_active"], r["created_at"]]
        for r in rows
    ])


def _export_orders_csv():
    db = get_db()
    rows = db.execute("SELECT id, user_id, full_name, phone, email, address, city, zip, country, total_eur, shipping_fee_eur, payment_method, payment_status, status, created_at FROM orders ORDER BY id").fetchall()
    header = ["id", "user_id", "full_name", "phone", "email", "address", "city", "zip", "country", "total_eur", "shipping_fee_eur", "payment_method", "payment_status", "status", "created_at"]
    return _generate_csv_response("orders-export.csv", header, [
        [r["id"], r["user_id"], r["full_name"], r["phone"], r["email"], r["address"], r["city"], r["zip"], r["country"], r["total_eur"], r["shipping_fee_eur"], r["payment_method"], r["payment_status"], r["status"], r["created_at"]]
        for r in rows
    ])


def _close_db_connection():
    if "db" in g:
        try:
            g.db.close()
        except Exception:
            pass
        g.pop("db", None)


def get_settings():
    settings = get_db().execute("SELECT * FROM settings LIMIT 1").fetchone()
    boolean_defaults = {
        "checkout_guest": True,
        "checkout_require_account": False,
        "checkout_cash_on_delivery": True,
        "checkout_bank_transfer": True,
        "security_2fa": False,
        "notification_new_order": True,
        "notification_cancelled_order": True,
        "notification_low_stock": True,
        "notification_new_customer": False,
        "notification_login_failure": False,
        "notification_system_errors": False,
        "notification_security_alerts": False,
        "product_stock_management": True,
        "product_out_of_stock": False,
    }
    text_defaults = {
        "shop_name": "GOLD Aura",
        "shop_logo": "",
        "shop_favicon": "",
        "shop_email": "contact@goldaura.com",
        "shop_phone": "+212 6 08 35 61 88",
        "shop_whatsapp": "",
        "shop_address": "Casablanca, Maroc",
        "shop_currency": "DH",
        "shop_timezone": "Africa/Casablanca",
        "shop_language": "fr",
        "theme_primary": "#d4af37",
        "theme_secondary": "#111111",
        "theme_admin": "clair",
        "login_background": "",
        "admin_logo": "",
        "shipping_delay": "2 à 4 jours",
        "security_password": "",
        "security_username": "",
        "smtp_shop_email": "contact@goldaura.com",
        "smtp_host": "",
        "smtp_username": "",
        "smtp_password": "",
        "smtp_sender": "GOLD Aura",
        "instagram_url": "",
        "maintenance_message": "",
        "maintenance_end_at": "",
        "product_default_image": "",
    }
    int_defaults = {
        "checkout_min_amount": 0,
        "security_session_timeout": 60,
        "smtp_port": 587,
        "product_default_stock": 25,
        "maintenance_mode_enabled": False,
    }
    if not settings:
        return {
            **text_defaults,
            **{key: value for key, value in int_defaults.items()},
            "shipping_threshold_eur": 500,
            "shipping_fee_eur": 15,
            "shipping_city_pricing": 1,
            "shipping_unknown_city_fee": 15,
            **{key: value for key, value in boolean_defaults.items()},
        }
    result = {
        **{key: settings[key] if key in settings.keys() and settings[key] is not None else default for key, default in text_defaults.items()},
        **{key: _coerce_int(settings[key] if key in settings.keys() else default, default) for key, default in int_defaults.items()},
        "shipping_threshold_eur": _coerce_int(settings["shipping_threshold_eur"] if "shipping_threshold_eur" in settings.keys() else 500, 500),
        "shipping_fee_eur": _coerce_int(settings["shipping_fee_eur"] if "shipping_fee_eur" in settings.keys() else 15, 15),
        "shipping_city_pricing": _coerce_int(settings["shipping_city_pricing"] if "shipping_city_pricing" in settings.keys() else 1, 1),
        "shipping_unknown_city_fee": _coerce_int(settings["shipping_unknown_city_fee"] if "shipping_unknown_city_fee" in settings.keys() else None, _coerce_int(settings["shipping_fee_eur"] if "shipping_fee_eur" in settings.keys() else 15, 15)),
        **{key: _coerce_bool(settings[key] if key in settings.keys() else None, default) for key, default in boolean_defaults.items()},
    }
    return result


def build_whatsapp_url(phone_number):
    normalized_phone = normalize_phone_value(phone_number)
    wa_number = re.sub(r"\D", "", normalized_phone or "")
    if wa_number.startswith("00"):
        wa_number = wa_number[2:]
    if not 8 <= len(wa_number) <= 15:
        return ""
    return f"https://wa.me/{wa_number}"


def convert_legacy_monetary_values(db=None):
    if db is None:
        db = get_db()
    db.execute(
        "UPDATE products SET price_eur = CAST(price_eur / 100 AS INTEGER) WHERE price_eur >= 1000"
    )
    db.execute(
        "UPDATE products SET old_price_eur = CAST(old_price_eur / 100 AS INTEGER) WHERE old_price_eur >= 1000"
    )
    db.execute(
        "UPDATE settings SET shipping_threshold_eur = CAST(shipping_threshold_eur / 100 AS INTEGER) WHERE shipping_threshold_eur >= 1000"
    )
    db.execute(
        "UPDATE settings SET shipping_fee_eur = CAST(shipping_fee_eur / 100 AS INTEGER) WHERE shipping_fee_eur >= 1000"
    )
    return True


def get_shipping_fee(city):
    db = get_db()
    # Prefer legacy shipping_cities overrides when present, then fall back to shipping_prices.
    try:
        row = db.execute(
            "SELECT fee_eur FROM shipping_cities WHERE city=? COLLATE NOCASE",
            (city,),
        ).fetchone()
        if row is not None:
            fee = row["fee_eur"] if "fee_eur" in row.keys() else None
            if fee is not None:
                return int(fee)
    except Exception:
        pass

    try:
        row = db.execute(
            "SELECT price FROM shipping_prices WHERE city=? COLLATE NOCASE",
            (city,),
        ).fetchone()
        if row is not None:
            price = row["price"] if "price" in row.keys() else None
            if price is not None:
                return int(price)
    except Exception:
        pass

    return None


def get_effective_shipping_fee(city, total=0, settings=None):
    if settings is None:
        settings = get_settings()
    threshold = int(settings.get("shipping_threshold_eur", 0) or 0)
    if total <= 0 or total >= threshold:
        return 0

    use_city_pricing = bool(int(settings.get("shipping_city_pricing", 1) or 1))
    default_fee = int(settings.get("shipping_fee_eur", 0) or 0)
    unknown_fee = int(settings.get("shipping_unknown_city_fee", default_fee) or default_fee)
    city_name = (city or "").strip()

    if not use_city_pricing:
        return default_fee

    if city_name:
        city_fee = get_shipping_fee(city_name)
        if city_fee is not None:
            return city_fee
        return unknown_fee

    return default_fee

def get_shipping_city_by_name(city):
    return get_db().execute(
        "SELECT * FROM shipping_cities WHERE city=? COLLATE NOCASE",
        (city,),
    ).fetchone()

def postal_code_pattern_matches(stored_value, postal_code):
    if not stored_value or not postal_code:
        return False
    normalized_code = normalize_postal_code(postal_code)
    if not normalized_code:
        return False
    stored = str(stored_value).strip()
    if "-" in stored:
        parts = [part.strip() for part in stored.split("-", 1)]
        if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
            lower = parts[0].zfill(5)
            upper = parts[1].zfill(5)
            return lower <= normalized_code <= upper
    return normalize_postal_code(stored) == normalized_code


def has_shipping_postal_codes_for_city(city_id):
    row = get_db().execute(
        "SELECT 1 FROM shipping_postal_codes WHERE shipping_city_id=? LIMIT 1",
        (city_id,),
    ).fetchone()
    return bool(row)


def is_postal_code_valid_for_city(city_id, postal_code):
    normalized = normalize_postal_code(postal_code)
    if not normalized:
        return False
    rows = get_db().execute(
        "SELECT postal_code FROM shipping_postal_codes WHERE shipping_city_id=?",
        (city_id,),
    ).fetchall()
    for row in rows:
        if postal_code_pattern_matches(row["postal_code"], normalized):
            return True
    return False


def get_shipping_cities():
    db = get_db()
    try:
        return db.execute("SELECT city, fee_eur FROM shipping_cities ORDER BY city").fetchall()
    except Exception:
        try:
            return db.execute("SELECT city, price as fee_eur FROM shipping_prices ORDER BY city").fetchall()
        except Exception:
            return []

@app.route("/shipping/cities/search")
def shipping_cities_search():
    q = request.args.get("q", "").strip()
    db = get_db()
    if q:
        rows = db.execute(
            "SELECT city, fee_eur FROM shipping_cities WHERE city LIKE ? ORDER BY city LIMIT 10",
            (f"%{q}%",),
        ).fetchall()
    else:
        rows = db.execute(
            "SELECT city, fee_eur FROM shipping_cities ORDER BY city LIMIT 10"
        ).fetchall()
    return jsonify([{"city": r["city"], "fee_eur": r["fee_eur"]} for r in rows])

@app.route("/shipping/validate-zip")
def shipping_validate_zip():
    city = request.args.get("city", "").strip()
    postal_code = request.args.get("zip", "").strip()
    normalized = normalize_postal_code(postal_code)
    if not normalized:
        return jsonify(valid=False, message="Le code postal doit contenir exactement 5 chiffres.")
    matched_city = get_shipping_city_by_name(city)
    if not matched_city:
        return jsonify(valid=True)
    if not has_shipping_postal_codes_for_city(matched_city["id"]):
        return jsonify(valid=True)
    valid = is_postal_code_valid_for_city(matched_city["id"], normalized)
    return jsonify(
        valid=valid,
        message="Le code postal ne correspond pas à la ville sélectionnée." if not valid else None,
    )

@app.route("/shipping/calculate")
def shipping_calculate():
    city = request.args.get("city", "").strip()
    payment_method = request.args.get("payment_method", "").strip()
    items, total = cart_items_and_total()
    settings = get_settings()
    shipping = get_effective_shipping_fee(city, total=total, settings=settings)
    return jsonify(
        city=city,
        payment_method=payment_method,
        subtotal=total,
        shipping=shipping,
        grand=total + shipping,
    )

def cart_items_and_total():
    cart = get_cart()
    if not cart: return [], 0
    ids = tuple(int(i) for i in cart.keys())
    placeholders = ",".join("?" * len(ids))
    rows = get_db().execute(
        f"SELECT * FROM products WHERE id IN ({placeholders})", ids
    ).fetchall()
    items, total = [], 0
    for r in rows:
        qty = int(cart[str(r["id"])])
        sub = r["price_eur"] * qty
        total += sub
        items.append({"product": r, "qty": qty, "subtotal": sub})
    return items, total

@app.context_processor
def inject_globals():
    cart = session.get("cart", {})
    settings = get_settings()
    return dict(
        user=current_user(),
        cart_count=sum(int(q) for q in cart.values()),
        stripe_public=STRIPE_PUBLIC,
        is_ceo=is_ceo,
        is_super_ceo=is_super_ceo,
        is_administrator=is_administrator,
        is_admin_user=is_admin_user,
        get_user_role=get_user_role,
        settings=settings,
        mobile_whatsapp_url=build_whatsapp_url(settings.get("shop_whatsapp", "")),
        cms_page=getattr(g, "cms_page", None),
        cms_page_sections_html=getattr(g, "cms_page_sections_html", ""),
    )


def build_series(db, period, value_column="total_eur"):
    now = datetime.now()
    if period == "today":
        buckets = []
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        for i in range(6):
            bucket_start = start + timedelta(hours=i * 4)
            bucket_end = bucket_start + timedelta(hours=4)
            row = db.execute(
                f"SELECT COALESCE(SUM({value_column}),0) AS total FROM orders WHERE created_at >= ? AND created_at < ?",
                (bucket_start.strftime("%Y-%m-%d %H:%M:%S"), bucket_end.strftime("%Y-%m-%d %H:%M:%S")),
            ).fetchone()
            label = bucket_start.strftime("%Hh")
            buckets.append({"label": label, "value": int(row["total"] or 0)})
        return buckets
    if period == "7d":
        labels = []
        for i in range(7):
            day = now.date() - timedelta(days=6 - i)
            labels.append(day.strftime("%d %b"))
        rows = db.execute(
            "SELECT strftime('%Y-%m-%d', created_at) AS day, COALESCE(SUM(total_eur),0) AS total FROM orders WHERE created_at >= ? GROUP BY day ORDER BY day",
            ((now - timedelta(days=6)).strftime("%Y-%m-%d 00:00:00"),),
        ).fetchall()
        lookup = {row["day"]: int(row["total"] or 0) for row in rows}
        return [{"label": label, "value": lookup.get((now.date() - timedelta(days=6 - i)).strftime("%Y-%m-%d"), 0)} for i, label in enumerate(labels)]
    if period == "30d":
        labels = []
        for i in range(30):
            day = now.date() - timedelta(days=29 - i)
            labels.append(day.strftime("%d"))
        rows = db.execute(
            "SELECT strftime('%Y-%m-%d', created_at) AS day, COALESCE(SUM(total_eur),0) AS total FROM orders WHERE created_at >= ? GROUP BY day ORDER BY day",
            ((now - timedelta(days=29)).strftime("%Y-%m-%d 00:00:00"),),
        ).fetchall()
        lookup = {row["day"]: int(row["total"] or 0) for row in rows}
        return [{"label": label, "value": lookup.get((now.date() - timedelta(days=29 - i)).strftime("%Y-%m-%d"), 0)} for i, label in enumerate(labels)]
    labels = []
    for i in range(12):
        month = (now.month - i - 1) % 12 + 1
        year = now.year - (1 if now.month - i <= 1 else 0)
        labels.append(datetime(year, month, 1).strftime("%b %Y"))
    rows = db.execute(
        "SELECT strftime('%Y-%m', created_at) AS month, COALESCE(SUM(total_eur),0) AS total FROM orders GROUP BY month ORDER BY month"
    ).fetchall()
    lookup = {row["month"]: int(row["total"] or 0) for row in rows}
    data = []
    for i in range(12):
        month = (now.month - i - 1) % 12 + 1
        year = now.year - (1 if now.month - i <= 1 else 0)
        key = f"{year:04d}-{month:02d}"
        data.append({"label": datetime(year, month, 1).strftime("%b %Y"), "value": lookup.get(key, 0)})
    return list(reversed(data))


from services.order_service import build_order_series
from services.shop_service import update_order_status

def parse_maintenance_end_at(raw_value):
    if not raw_value:
        return None
    try:
        return datetime.fromisoformat(raw_value)
    except ValueError:
        return None


@app.before_request
def inject_page_builder_runtime():
    endpoint = request.endpoint or ""
    use_draft = request.args.get("builder_preview") == "1" and request.args.get("builder_state") == "draft"
    try:
        g.cms_page = get_page_runtime_context(endpoint, use_draft=use_draft)
    except Exception:
        g.cms_page = None
    try:
        cms_data = g.cms_page.get("data") if isinstance(g.cms_page, dict) else {}
        sections = cms_data.get("sections") if isinstance(cms_data, dict) else []
        g.cms_page_sections_html = render_page_sections_html(sections) if sections else ""
    except Exception:
        g.cms_page_sections_html = ""

@app.before_request
def enforce_maintenance_mode():
    if request.path.startswith("/admin") or request.path.startswith("/static"):
        return
    if request.endpoint in {"login", "logout", "register"}:
        return
    user = current_user()
    if user and is_admin_user(user):
        return
    settings = get_settings()
    if not settings.get("maintenance_mode_enabled"):
        return
    end_at = parse_maintenance_end_at(settings.get("maintenance_end_at", ""))
    countdown = None
    if end_at:
        remaining = end_at - datetime.now()
        if remaining.total_seconds() > 0:
            days = remaining.days
            hours, remainder = divmod(remaining.seconds, 3600)
            minutes, _ = divmod(remainder, 60)
            parts = []
            if days:
                parts.append(f"{days}j")
            if hours:
                parts.append(f"{hours}h")
            if minutes:
                parts.append(f"{minutes}m")
            countdown = " ".join(parts) if parts else "moins d'une minute"
    response = make_response(render_template("maintenance.html", settings=settings, countdown=countdown), 503)
    response.headers["Retry-After"] = "300"
    return response

# ---------- Blueprint registration ----------
from blueprints.main import main_bp
from blueprints.auth import auth_bp
from blueprints.shop import shop_bp
from blueprints.admin import admin_bp
import blueprints.admin.routes

app.register_blueprint(main_bp)
app.register_blueprint(auth_bp)
app.register_blueprint(shop_bp)
app.register_blueprint(admin_bp)

with app.app_context():
    try:
        sync_page_registry(app)
    except Exception:
        pass

# Keep legacy bare endpoint names for existing templates and code.
legacy_route_aliases = [
    ("main.index", "index", "/", ["GET"]),
    ("main.newsletter_subscribe", "newsletter_subscribe", "/newsletter/subscribe", ["POST"]),
    ("main.about", "about", "/a-propos", ["GET"]),
    ("main.contact", "contact", "/contact", ["GET", "POST"]),
    ("main.account", "account", "/compte", ["GET"]),
    ("main.account_orders", "account_orders", "/account/orders", ["GET"]),
    ("main.account_order_detail", "account_order_detail", "/account/orders/<int:oid>", ["GET"]),
    ("main.account_order_tracking", "account_order_tracking", "/account/orders/<int:oid>/tracking", ["GET"]),
    ("main.favorites", "favorites", "/favoris", ["GET"]),
    ("main.fav_toggle", "fav_toggle", "/favoris/toggle/<int:pid>", ["POST"]),
    ("auth.login", "login", "/login", ["GET", "POST"]),
    ("auth.forgot_password", "forgot_password", "/forgot-password", ["GET", "POST"]),
    ("auth.reset_password", "reset_password", "/reset-password/<token>", ["GET", "POST"]),
    ("auth.register", "register", "/register", ["GET", "POST"]),
    ("auth.logout", "logout", "/logout", ["GET"]),
    ("shop.boutique", "boutique", "/boutique", ["GET"]),
    ("shop.api_products", "api_products", "/api/products", ["GET"]),
    ("shop.product_detail", "product_detail", "/produit/<slug>", ["GET"]),
    ("shop.cart_add", "cart_add", "/cart/add/<int:pid>", ["POST"]),
    ("shop.cart_update", "cart_update", "/cart/update/<int:pid>", ["POST"]),
    ("shop.cart", "cart", "/cart", ["GET"]),
    ("shop.checkout", "checkout", "/checkout", ["GET", "POST"]),
    ("admin.admin", "admin", "/admin", ["GET"]),
    ("admin.admin_products", "admin_products", "/admin/products", ["GET"]),
    ("admin.admin_dashboard", "admin_dashboard", "/admin/dashboard", ["GET"]),
    ("admin.admin_homepage", "admin_homepage", "/admin/homepage", ["GET"]),
    ("admin.admin_about", "admin_about", "/admin/about", ["GET", "POST"]),
    ("admin.admin_home_hero", "admin_home_hero", "/admin/home/hero", ["GET", "POST"]),
    ("admin.admin_homepage_section_new", "admin_homepage_section_new", "/admin/homepage/section/new", ["GET", "POST"]),
    ("admin.admin_homepage_section_edit", "admin_homepage_section_edit", "/admin/homepage/section/<int:section_id>/edit", ["GET", "POST"]),
    ("admin.admin_homepage_section_delete", "admin_homepage_section_delete", "/admin/homepage/section/<int:section_id>/delete", ["POST"]),
    ("admin.admin_homepage_action", "admin_homepage_action", "/admin/homepage/action", ["POST"]),
    ("admin.admin_statistics", "admin_statistics", "/admin/statistics", ["GET"]),
    ("admin.admin_users", "admin_users", "/admin/users", ["GET", "POST"]),
    ("admin.admin_settings", "admin_settings", "/admin/settings", ["GET", "POST"]),
    ("admin.admin_categories", "admin_categories", "/admin/categories", ["GET", "POST"]),
    ("admin.admin_users_add", "admin_users_add", "/admin/users/add", ["POST"]),
    ("admin.admin_users_edit", "admin_users_edit", "/admin/users/<int:uid>/edit", ["POST"]),
    ("admin.admin_users_administrator_add", "admin_users_administrator_add", "/admin/users/administrator/add", ["POST"]),
    ("admin.admin_users_administrator_edit", "admin_users_administrator_edit", "/admin/users/administrator/<int:uid>/edit", ["POST"]),
    ("admin.admin_users_client_add", "admin_users_client_add", "/admin/users/client/add", ["POST"]),
    ("admin.admin_users_client_edit", "admin_users_client_edit", "/admin/users/client/<int:uid>/edit", ["POST"]),
    ("admin.admin_users_toggle_admin", "admin_users_toggle_admin", "/admin/users/<int:uid>/toggle-admin", ["POST"]),
    ("admin.admin_users_toggle_status", "admin_users_toggle_status", "/admin/users/<int:uid>/toggle-status", ["POST"]),
    ("admin.admin_users_delete", "admin_users_delete", "/admin/users/<int:uid>/delete", ["POST"]),
    ("admin.history", "history", "/history", ["GET"]),
    ("admin.admin_order_view", "admin_order_view", "/admin/orders/<int:oid>", ["GET"]),
    ("admin.admin_order_status", "admin_order_status", "/admin/orders/<int:oid>/status", ["GET", "POST"]),
    ("admin.admin_order_invoice", "admin_order_invoice", "/admin/orders/<int:oid>/invoice", ["GET"]),
    ("admin.admin_order_delete", "admin_order_delete", "/admin/orders/<int:oid>/delete", ["POST"]),
    ("admin.admin_stock", "admin_stock", "/admin/stock/<int:pid>", ["POST"]),
    ("admin.admin_prices", "admin_prices", "/admin/prices", ["POST"]),
    ("admin.admin_shipping", "admin_shipping", "/admin/shipping", ["GET"]),
    ("admin.admin_shipping_draft_save", "admin_shipping_draft_save", "/admin/shipping/draft/save", ["POST"]),
    ("admin.admin_shipping_publish", "admin_shipping_publish", "/admin/shipping/publish", ["POST"]),
    ("admin.admin_shipping_draft_discard", "admin_shipping_draft_discard", "/admin/shipping/draft/discard", ["POST"]),
    ("admin.admin_shipping_city_add", "admin_shipping_city_add", "/admin/shipping/city/add", ["POST"]),
    ("admin.admin_shipping_city_update", "admin_shipping_city_update", "/admin/shipping/city/<int:cid>/update", ["POST"]),
    ("admin.admin_shipping_city_delete", "admin_shipping_city_delete", "/admin/shipping/city/<int:cid>/delete", ["POST"]),
    ("admin.admin_price", "admin_price", "/admin/price/<int:pid>", ["POST"]),
    ("admin.admin_product_draft_save", "admin_product_draft_save", "/admin/product/<int:pid>/draft/save", ["POST"]),
    ("admin.admin_product_draft_discard", "admin_product_draft_discard", "/admin/product/<int:pid>/draft/discard", ["POST"]),
    ("admin.admin_product_add", "admin_product_add", "/admin/product/add", ["GET", "POST"]),
    ("admin.admin_product_edit", "admin_product_edit", "/admin/product/<int:pid>/edit", ["GET", "POST"]),
    ("admin.admin_product_delete", "admin_product_delete", "/admin/product/<int:pid>/delete", ["POST"]),
]
for original, alias, rule, methods in legacy_route_aliases:
    view_func = app.view_functions.get(original)
    if view_func:
        try:
            app.add_url_rule(rule, endpoint=alias, view_func=view_func, methods=methods)
        except AssertionError:
            pass

# ---------- Admin ----------
# Legacy admin routes live in blueprints/admin/routes.py and are mounted through the admin blueprint.
'''
@app.route("/admin")
@admin_required
def admin():
    return admin_products()


@app.route("/admin/products")
@admin_required
def admin_products():
    db = get_db()
    q = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    sort = request.args.get("sort", "newest")
    sql = (
        "SELECT p.*, COALESCE(c.name, p.category) AS category_name "
        "FROM products p LEFT JOIN categories c ON p.category_id = c.id "
        "WHERE 1=1"
    )
    args = []
    if category:
        sql += " AND COALESCE(c.name, p.category) = ?"
        args.append(category)
    if q:
        sql += " AND p.name LIKE ?"
        args.append(f"%{q}%")
    sql += {
        "price_asc": " ORDER BY p.price_eur ASC",
        "price_desc": " ORDER BY p.price_eur DESC",
        "newest": " ORDER BY p.id DESC",
        "oldest": " ORDER BY p.id ASC",
        "stock": " ORDER BY p.stock ASC",
    }.get(sort, " ORDER BY p.id DESC")
    products = db.execute(sql, args).fetchall()
    categories = get_categories(db)
    return render_template(
        "admin_products.html",
        products=products,
        categories=categories,
        q=q,
        category=category,
        sort=sort,
    )

@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():
    db = get_db()
    period = request.args.get("range", "30d")
    current_admin = current_user()
    total_revenue = db.execute("SELECT COALESCE(SUM(total_eur),0) AS total FROM orders").fetchone()["total"]
    total_orders = db.execute("SELECT COUNT(*) AS count FROM orders").fetchone()["count"]
    total_products = db.execute("SELECT COUNT(*) AS count FROM products").fetchone()["count"]
    total_categories = db.execute("SELECT COUNT(*) AS count FROM categories").fetchone()["count"]
    total_customers = db.execute("SELECT COUNT(*) AS count FROM users WHERE role='customer'").fetchone()["count"]
    total_admins = db.execute("SELECT COUNT(*) AS count FROM users WHERE role!='customer'").fetchone()["count"]
    pending_orders = db.execute("SELECT COUNT(*) AS count FROM orders WHERE LOWER(status)='pending'").fetchone()["count"]
    delivered_orders = db.execute("SELECT COUNT(*) AS count FROM orders WHERE LOWER(status)='delivered'").fetchone()["count"]
    low_stock_threshold = 5
    low_stock_products = db.execute(
        "SELECT * FROM products WHERE stock <= ? ORDER BY stock ASC LIMIT 6",
        (low_stock_threshold,),
    ).fetchall()
    recent_orders = db.execute(
        """
        SELECT o.*, u.username AS user_username
        FROM orders o
        LEFT JOIN users u ON o.user_id = u.id
        ORDER BY o.id DESC
        LIMIT 10
        """
    ).fetchall()
    top_products = db.execute(
        """
        SELECT p.id, p.name, p.image, p.stock,
               COALESCE(SUM(oi.quantity),0) AS units_sold,
               COALESCE(SUM(oi.quantity * oi.unit_price_eur),0) AS revenue
        FROM products p
        LEFT JOIN order_items oi ON oi.product_id = p.id
        GROUP BY p.id
        ORDER BY units_sold DESC, revenue DESC
        LIMIT 5
        """
    ).fetchall()
    recent_customers = db.execute(
        "SELECT * FROM users WHERE is_admin=0 ORDER BY created_at DESC LIMIT 5"
    ).fetchall()
    activity_items = []
    for order in db.execute("SELECT id, created_at FROM orders ORDER BY id DESC LIMIT 4").fetchall():
        activity_items.append({"type": "order", "title": "Nouvelle commande", "meta": f"Commande #{order['id']}", "date": order['created_at'] or ""})
    for product in db.execute("SELECT id, name FROM products ORDER BY id DESC LIMIT 3").fetchall():
        activity_items.append({"type": "product", "title": "Produit ajouté", "meta": product['name'], "date": f"product:{product['id']}"})
    for user in db.execute("SELECT id, username, created_at FROM users WHERE is_admin=0 ORDER BY id DESC LIMIT 3").fetchall():
        activity_items.append({"type": "customer", "title": "Nouveau client", "meta": user['username'] or f"client #{user['id']}", "date": user['created_at'] or ""})
    for draft in db.execute("SELECT saved_at FROM settings_drafts ORDER BY saved_at DESC LIMIT 1").fetchall():
        activity_items.append({"type": "shipping", "title": "Prix de livraison modifié", "meta": "Paramètres", "date": draft['saved_at'] or ""})
    for draft in db.execute("SELECT saved_at FROM product_drafts ORDER BY saved_at DESC LIMIT 1").fetchall():
        activity_items.append({"type": "product", "title": "Produit mis à jour", "meta": "Brouillon", "date": draft['saved_at'] or ""})
    activity_items = sorted(activity_items, key=lambda item: item['date'] if isinstance(item['date'], str) else str(item['date']), reverse=True)[:8]
    top_cities = db.execute(
        """
        SELECT city, COUNT(*) AS order_count, COALESCE(SUM(total_eur),0) AS revenue
        FROM orders
        WHERE city IS NOT NULL AND trim(city) <> ''
        GROUP BY city
        ORDER BY order_count DESC, revenue DESC
        LIMIT 5
        """
    ).fetchall()
    average_order_value = round(total_revenue / total_orders, 2) if total_orders else 0
    conversion_rate = round((total_orders / total_customers) * 100, 2) if total_customers else 0
    shipping_city_count = db.execute("SELECT COUNT(*) AS count FROM shipping_cities").fetchone()["count"]
    revenue_series = build_series(db, period)
    order_series = build_series(db, period)
    now = datetime.now()
    return render_template(
        "admin.html",
        current_admin=current_admin,
        total_revenue=total_revenue,
        total_orders=total_orders,
        total_products=total_products,
        total_categories=total_categories,
        total_customers=total_customers,
        total_admins=total_admins,
        pending_orders=pending_orders,
        delivered_orders=delivered_orders,
        low_stock_products=low_stock_products,
        recent_orders=recent_orders,
        top_products=top_products,
        recent_customers=recent_customers,
        activity_items=activity_items,
        top_cities=top_cities,
        average_order_value=average_order_value,
        conversion_rate=conversion_rate,
        shipping_city_count=shipping_city_count,
        revenue_series=revenue_series,
        order_series=order_series,
        period=period,
        low_stock_threshold=low_stock_threshold,
        now=now,
        categories=get_categories(db),
    )

@app.route("/admin/homepage")
@admin_required
def admin_homepage():
    db = get_db()
    sections = db.execute(
        "SELECT hs.*, COALESCE(c.name, '') AS category_name "
        "FROM homepage_sections hs "
        "LEFT JOIN categories c ON hs.category_id = c.id "
        "ORDER BY hs.sort_order ASC"
    ).fetchall()
    products = db.execute(
        "SELECT p.*, COALESCE(c.name, p.category) AS category_name "
        "FROM products p LEFT JOIN categories c ON p.category_id = c.id "
        "ORDER BY p.name COLLATE NOCASE"
    ).fetchall()
    assignments = get_homepage_section_product_ids(db)
    product_map = {product['id']: product for product in products}
    enriched_sections = []
    for section in sections:
        assigned_ids = assignments.get(section['id'], [])
        selected_products = [product_map[pid] for pid in assigned_ids if pid in product_map]
        section_data = dict(section)
        section_data['selected_products'] = selected_products
        enriched_sections.append(section_data)
    return render_template(
        "admin_homepage.html",
        sections=enriched_sections,
        products=products,
    )


def _redirect_with_admin_tab(endpoint):
    active_tab = (request.args.get("tab") or request.form.get("tab") or "").strip()
    if active_tab:
        return redirect(url_for(endpoint, tab=active_tab))
    return redirect(url_for(endpoint))


@app.route("/admin/about", methods=["GET", "POST"])
@admin_required
def admin_about():
    db = get_db()
    about = get_about_page(db)
    if request.method == "POST":
        if request.form.get("action") == "reset_about_defaults":
            db.execute(
                "UPDATE about_page SET title = ?, subtitle = ?, summary = ?, alternate_summary = ?, image_url = ?, video_url = ?, media_type = ?, media_file = ?, highlighted_value = ?, font_family = ?, title_size = ?, subtitle_size = ?, summary_size = ?, paragraph_size = ?, value_size = ?, title_color = ?, subtitle_color = ?, text_color = ?, background_color = ?, value_color = ?, alignment = ?, max_width = ?, spacing = ?, paragraph_spacing = ?, animation = ?, animation_duration = ? WHERE id = ?",
                (
                    "La Maison",
                    "L'art de l'or et de l'élégance",
                    "GOLD Aura est une marque de luxe, dédiée à la beauté et à l'élégance. Nous proposons une sélection haut de gamme de produits de parfumerie et cosmétiques enrichis en ingrédients nobles.",
                    "Une maison où chaque détail brille et chaque parfum raconte une histoire.",
                    "",
                    "",
                    "image",
                    "",
                    "Luxe, audace et raffinement",
                    "Playfair Display",
                    48,
                    28,
                    18,
                    18,
                    16,
                    "#111111",
                    "#4a4a4a",
                    "#333333",
                    "#ffffff",
                    "#d4af37",
                    "left",
                    800,
                    24,
                    18,
                    "fade",
                    0.8,
                    about["id"],
                ),
            )
            db.execute("DELETE FROM about_paragraphs WHERE about_page_id = ?", (about["id"],))
            db.execute("DELETE FROM about_values WHERE about_page_id = ?", (about["id"],))
            default_paragraphs = [
                {"title": "Notre héritage", "content": "Depuis sa création, GOLD Aura célèbre l'élégance intemporelle à travers une maroquinerie d'exception. Chaque pièce est imaginée comme un bijou : pensée pour durer, façonnée pour briller.", "image_url": ""},
                {"title": "Savoir-faire", "content": "Nos ateliers conjuguent savoir-faire artisanal et matériaux nobles — cuirs pleine fleur, chaînes plaquées or, finitions polies à la main.", "image_url": ""},
                {"title": "Service sur mesure", "content": "Nous sommes fiers de proposer un service client personnalisé, avec des conseils sur mesure et une livraison rapide dans tout le pays.", "image_url": ""},
            ]
            for index, paragraph in enumerate(default_paragraphs):
                db.execute(
                    "INSERT INTO about_paragraphs(about_page_id, title, content, image_url, sort_order) VALUES (?,?,?,?,?)",
                    (about["id"], paragraph["title"], paragraph["content"], paragraph["image_url"], index),
                )
            default_values = [
                {"icon": "bi-star-fill", "title": "Artisanat", "description": "Des finitions précises par des artisans d'exception."},
                {"icon": "bi-droplet-fill", "title": "Dorure", "description": "Touches dorées élégantes pour un raffinement ultime."},
                {"icon": "bi-patch-check-fill", "title": "Exclusivité", "description": "Collections limitées créées pour des moments rares."},
            ]
            for index, value in enumerate(default_values):
                db.execute(
                    "INSERT INTO about_values(about_page_id, icon, title, description, sort_order) VALUES (?,?,?,?,?)",
                    (about["id"], value["icon"], value["title"], value["description"], index),
                )
            db.commit()
            flash("Page À propos réinitialisée aux valeurs par défaut.", "success")
            return _redirect_with_admin_tab("admin_about")

        title = request.form.get("title", "").strip()
        subtitle = request.form.get("subtitle", "").strip()
        summary = request.form.get("summary", "").strip()
        alternate_summary = request.form.get("alternate_summary", "").strip()
        highlighted_value = request.form.get("highlighted_value", "").strip()
        alignment = request.form.get("alignment", "left").strip()
        max_width = int(request.form.get("max_width", 800) or 800)
        spacing = int(request.form.get("spacing", 24) or 24)
        paragraph_spacing = int(request.form.get("paragraph_spacing", 18) or 18)
        font_family = request.form.get("font_family", "Playfair Display").strip()
        title_size = int(request.form.get("title_size", 48) or 48)
        subtitle_size = int(request.form.get("subtitle_size", 28) or 28)
        summary_size = int(request.form.get("summary_size", 18) or 18)
        paragraph_size = int(request.form.get("paragraph_size", 18) or 18)
        value_size = int(request.form.get("value_size", 16) or 16)
        title_color = request.form.get("title_color", "#111111").strip()
        subtitle_color = request.form.get("subtitle_color", "#4a4a4a").strip()
        text_color = request.form.get("text_color", "#333333").strip()
        background_color = request.form.get("background_color", "#ffffff").strip()
        value_color = request.form.get("value_color", "#d4af37").strip()
        animation = request.form.get("animation", "fade").strip()
        animation_duration = float(request.form.get("animation_duration", 0.8) or 0.8)
        # Unified media handling: support uploads, local video formats and YouTube URLs
        media_url = request.form.get("media_url", "").strip()
        media_file = about.get("media_file", "")
        image_url = about.get("image_url", "")
        video_url = about.get("video_url", "")
        media_type = about.get("media_type", "image")

        upload_image = request.files.get("media_file_image")
        upload_video = request.files.get("media_file_video")
        # Prefer uploaded files
        if upload_image and upload_image.filename:
            saved = save_media_upload(upload_image, ALLOWED_IMAGE_EXTENSIONS, max_size=MAX_IMAGE_SIZE)
            if saved is None:
                flash("Le fichier image n'est pas valide ou dépasse la taille autorisée.", "danger")
                return _redirect_with_admin_tab("admin_about")
            media_file = saved
            media_type = "image"
            image_url = ""
            video_url = ""
        elif upload_video and upload_video.filename:
            saved = save_media_upload(upload_video, ALLOWED_VIDEO_EXTENSIONS)
            if saved is None:
                flash("Le fichier vidéo n'est pas valide ou dépasse la taille autorisée.", "danger")
                return _redirect_with_admin_tab("admin_about")
            media_file = saved
            media_type = "video"
            image_url = ""
            video_url = ""
        else:
            # Use entered URL if present
            if media_url:
                yid = extract_youtube_id(media_url)
                if yid:
                    media_type = "youtube"
                    media_file = ""
                    video_url = f"https://www.youtube.com/embed/{yid}"
                    image_url = ""
                else:
                    mtype = get_media_type(media_url)
                    if mtype == "video":
                        media_type = "video"
                        media_file = ""
                        video_url = media_url
                        image_url = ""
                    else:
                        media_type = "image"
                        media_file = ""
                        image_url = media_url
                        video_url = ""
            if request.form.get("delete_media") == "1":
                media_file = ""
                image_url = ""
                video_url = ""

        values = []
        value_icons = request.form.getlist("value_icon[]")
        value_titles = request.form.getlist("value_title[]")
        value_descriptions = request.form.getlist("value_description[]")
        for index, title_value in enumerate(value_titles):
            title_value = title_value.strip()
            description_value = value_descriptions[index].strip() if index < len(value_descriptions) else ""
            icon_value = value_icons[index].strip() if index < len(value_icons) else "bi-star-fill"
            if not title_value and not description_value:
                continue
            values.append({"icon": icon_value or "bi-star-fill", "title": title_value, "description": description_value})

        paragraphs = []
        paragraph_titles = request.form.getlist("paragraph_title[]")
        paragraph_contents = request.form.getlist("paragraph_content[]")
        paragraph_image_urls = request.form.getlist("paragraph_image_url[]")
        paragraph_images = request.files.getlist("paragraph_image[]")
        for index, content in enumerate(paragraph_contents):
            paragraph_title = paragraph_titles[index].strip() if index < len(paragraph_titles) else ""
            paragraph_content = content.strip()
            if not paragraph_content:
                continue
            image_url = paragraph_image_urls[index].strip() if index < len(paragraph_image_urls) else ""
            if index < len(paragraph_images):
                image_upload = paragraph_images[index]
                if image_upload and image_upload.filename:
                    saved = save_media_upload(image_upload, ALLOWED_IMAGE_EXTENSIONS, max_size=MAX_IMAGE_SIZE)
                    if saved is None:
                        flash("Le fichier d'image de paragraphe n'est pas valide ou dépasse la taille autorisée.", "danger")
                        return _redirect_with_admin_tab("admin_about")
                    image_url = saved
            paragraphs.append({"title": paragraph_title, "content": paragraph_content, "image_url": image_url})

        if not title:
            flash("Le titre de la page À propos est requis.", "danger")
            return _redirect_with_admin_tab("admin_about")

        db.execute(
            "UPDATE about_page SET title = ?, subtitle = ?, summary = ?, alternate_summary = ?, image_url = ?, video_url = ?, media_type = ?, media_file = ?, highlighted_value = ?, values_list = ?, font_family = ?, title_size = ?, subtitle_size = ?, summary_size = ?, paragraph_size = ?, value_size = ?, title_color = ?, subtitle_color = ?, text_color = ?, background_color = ?, value_color = ?, alignment = ?, max_width = ?, spacing = ?, paragraph_spacing = ?, animation = ?, animation_duration = ? WHERE id = ?",
            (
                title,
                subtitle,
                summary,
                alternate_summary,
                image_url,
                video_url,
                media_type,
                media_file,
                highlighted_value,
                "|".join([item["title"] for item in values if item["title"]]),
                font_family,
                title_size,
                subtitle_size,
                summary_size,
                paragraph_size,
                value_size,
                title_color,
                subtitle_color,
                text_color,
                background_color,
                value_color,
                alignment,
                max_width,
                spacing,
                paragraph_spacing,
                animation,
                animation_duration,
                about["id"],
            ),
        )
        db.execute("DELETE FROM about_paragraphs WHERE about_page_id = ?", (about["id"],))
        for index, paragraph in enumerate(paragraphs):
            db.execute(
                "INSERT INTO about_paragraphs(about_page_id, title, content, image_url, sort_order) VALUES (?,?,?,?,?)",
                (about["id"], paragraph["title"], paragraph["content"], paragraph["image_url"], index),
            )
        db.execute("DELETE FROM about_values WHERE about_page_id = ?", (about["id"],))
        for index, value in enumerate(values):
            db.execute(
                "INSERT INTO about_values(about_page_id, icon, title, description, sort_order) VALUES (?,?,?,?,?)",
                (about["id"], value["icon"], value["title"], value["description"], index),
            )
        db.commit()
        flash("Contenu À propos mis à jour.", "success")
        return _redirect_with_admin_tab("admin_about")
    return render_template("admin_about.html", about=about)


@app.route("/admin/home/hero", methods=["GET", "POST"])
@admin_required
def admin_home_hero():
    db = get_db()
    hero = get_home_hero(db)
    if request.method == "POST":
        if request.form.get("action") == "reset_hero_defaults":
            db.execute(
                "UPDATE home_hero SET eyebrow = ?, headline = ?, highlight = ?, subheadline = ?, button_text = ?, button_url = ?, background_url = ?, background_video_url = ?, text_position = ?, overlay_opacity = ?, text_color = ?, button_color = ?, animation = ?, text_transform = ? WHERE id = ?",
                (
                    "Collection 2026",
                    "GOLD Aura — L'élégance dorée",
                    "Brillance et audace",
                    "Découvrez nos créations de parfumerie et cosmétiques de prestige.",
                    "Découvrir",
                    "/boutique",
                    "",
                    "",
                    "center",
                    30,
                    "#ffffff",
                    "#d4af37",
                    "fade",
                    "none",
                    hero["id"],
                ),
            )
            db.commit()
            flash("Hero réinitialisé aux valeurs par défaut.", "success")
            return _redirect_with_admin_tab("admin_home_hero")

        eyebrow = request.form.get("eyebrow", "").strip()
        headline = request.form.get("headline", "").strip()
        highlight = request.form.get("highlight", "").strip()
        subheadline = request.form.get("subheadline", "").strip()
        button_text = request.form.get("button_text", "").strip()
        button_url = "/boutique"
        media_url = request.form.get("media_url", "").strip()
        upload_video = request.files.get("media_file_video")
        if upload_video and upload_video.filename:
            saved = save_media_upload(upload_video, ALLOWED_VIDEO_EXTENSIONS, target_dir=os.path.join(APP_DIR, "static", "uploads"))
            if saved is None:
                flash("Le fichier vidéo n'est pas valide ou dépasse la taille autorisée.", "danger")
                return _redirect_with_admin_tab("admin_home_hero")
            media_url = f"/static/{saved}"
        # preserve existing values unless a new media_url is provided
        background_url = hero.get("background_url", "")
        background_video_url = hero.get("background_video_url", "")
        if media_url:
            yid = extract_youtube_id(media_url)
            if yid:
                background_video_url = f"https://www.youtube-nocookie.com/embed/{yid}"
                background_url = ""
            else:
                mtype = get_media_type(media_url)
                if mtype == 'video':
                    background_video_url = media_url
                    background_url = ""
                else:
                    background_url = media_url
                    background_video_url = ""
        text_position = request.form.get("text_position", "center").strip()
        overlay_opacity = int(request.form.get("overlay_opacity", "30").strip() or 30)
        text_color = request.form.get("text_color", "#ffffff").strip()
        button_color = request.form.get("button_color", "#d4af37").strip()
        animation = request.form.get("animation", "fade").strip()
        text_transform = request.form.get("text_transform", "none").strip()
        if not headline:
            flash("Le titre principal du Hero est requis.", "danger")
            return _redirect_with_admin_tab("admin_home_hero")
        db.execute(
            "UPDATE home_hero SET eyebrow = ?, headline = ?, highlight = ?, subheadline = ?, button_text = ?, button_url = ?, background_url = ?, background_video_url = ?, text_position = ?, overlay_opacity = ?, text_color = ?, button_color = ?, animation = ?, text_transform = ? WHERE id = ?",
            (eyebrow, headline, highlight, subheadline, button_text, button_url, background_url, background_video_url, text_position, overlay_opacity, text_color, button_color, animation, text_transform, hero["id"]),
        )
        db.commit()
        flash("Contenu du Hero mis à jour.", "success")
        return _redirect_with_admin_tab("admin_home_hero")
    return render_template("admin_home_hero.html", hero=hero)


@app.route('/admin/homepage/section/new', methods=['GET', 'POST'])
@admin_required
def admin_homepage_section_new():
    db = get_db()
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        subtitle = request.form.get('subtitle', '').strip()
        category_id = request.form.get('category_id')
        sort_order = int(request.form.get('sort_order') or 0)
        max_products = int(request.form.get('max_products') or 0)
        if not title:
            flash('Le titre de la section est requis.', 'danger')
            return redirect(url_for('admin_homepage_section_new'))
        if not category_id or not category_id.isdigit():
            flash('La catégorie est requise.', 'danger')
            return redirect(url_for('admin_homepage_section_new'))

        product_ids = [int(pid) for pid in request.form.getlist('product_ids[]') if pid.isdigit()]
        valid_product_ids = []
        if product_ids:
            placeholders = ','.join('?' for _ in product_ids)
            valid_product_ids = [row['id'] for row in db.execute(
                f'SELECT id FROM products WHERE id IN ({placeholders}) AND category_id = ?',
                (*product_ids, int(category_id)),
            ).fetchall()]
            if len(valid_product_ids) != len(product_ids):
                flash('Des produits incompatibles ont été retirés de la sélection.', 'warning')

        slug = slugify(title)
        base_slug = slug
        counter = 1
        while db.execute('SELECT id FROM homepage_sections WHERE slug = ?', (slug,)).fetchone():
            slug = f"{base_slug}-{counter}"
            counter += 1

        db.execute(
            'INSERT INTO homepage_sections(slug, title, subtitle, category_id, sort_order, max_products) VALUES (?,?,?,?,?,?)',
            (slug, title, subtitle, int(category_id), sort_order, max_products),
        )
        section_id = db.execute('SELECT last_insert_rowid() AS id').fetchone()['id']
        for position, product_id in enumerate(valid_product_ids):
            db.execute(
                'INSERT INTO homepage_section_products(section_id, product_id, position) VALUES (?,?,?)',
                (section_id, product_id, position),
            )
        db.commit()
        flash('Section ajoutée avec succès.', 'success')
        return redirect(url_for('admin_homepage'))

    products = db.execute(
        'SELECT p.*, COALESCE(c.name, p.category) AS category_name FROM products p LEFT JOIN categories c ON p.category_id = c.id ORDER BY p.name COLLATE NOCASE'
    ).fetchall()
    categories = get_categories(db)
        current_category = int(category_id) if category_id and category_id.isdigit() else None
        return render_template('admin_homepage_section_form.html', section=None, products=products, selected_product_ids=[], categories=categories, current_category_id=current_category)

@app.route('/admin/homepage/section/<int:section_id>/edit', methods=['GET', 'POST'])
@admin_required
def admin_homepage_section_edit(section_id):
    db = get_db()
    section = get_homepage_section(section_id, db)
    if section is None:
        abort(404)

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        subtitle = request.form.get('subtitle', '').strip()
        category_id = request.form.get('category_id')
        sort_order = int(request.form.get('sort_order') or 0)
        max_products = int(request.form.get('max_products') or 0)
        if not title:
            flash('Le titre de la section est requis.', 'danger')
            return redirect(url_for('admin_homepage_section_edit', section_id=section_id))
        if not category_id or not category_id.isdigit():
            flash('La catégorie est requise.', 'danger')
            return redirect(url_for('admin_homepage_section_edit', section_id=section_id))

        product_ids = [int(pid) for pid in request.form.getlist('product_ids[]') if pid.isdigit()]
        valid_product_ids = []
        if product_ids:
            placeholders = ','.join('?' for _ in product_ids)
            valid_product_ids = [row['id'] for row in db.execute(
                f'SELECT id FROM products WHERE id IN ({placeholders}) AND category_id = ?',
                (*product_ids, int(category_id)),
            ).fetchall()]
            if len(valid_product_ids) != len(product_ids):
                flash('Des produits incompatibles ont été retirés de la sélection.', 'warning')

        db.execute(
            'UPDATE homepage_sections SET title = ?, subtitle = ?, category_id = ?, sort_order = ?, max_products = ? WHERE id = ?',
            (title, subtitle, int(category_id), sort_order, max_products, section_id),
        )
        db.execute('DELETE FROM homepage_section_products WHERE section_id = ?', (section_id,))
        for position, product_id in enumerate(valid_product_ids):
            db.execute(
                'INSERT INTO homepage_section_products(section_id, product_id, position) VALUES (?,?,?)',
                (section_id, product_id, position),
            )
        db.commit()
        flash('Section mise à jour.', 'success')
        return redirect(url_for('admin_homepage'))

    products = db.execute(
        'SELECT p.*, COALESCE(c.name, p.category) AS category_name FROM products p LEFT JOIN categories c ON p.category_id = c.id ORDER BY p.name COLLATE NOCASE'
    ).fetchall()
    categories = get_categories(db)
    selected_product_ids = get_section_product_ids(section_id, db)
    return render_template(
        'admin_homepage_section_form.html',
        section=section,
        products=products,
        selected_product_ids=selected_product_ids,
        categories=categories,
        current_category_id=section.category_id,
    )


@app.route('/admin/homepage/section/<int:section_id>/delete', methods=['POST'])
@admin_required
def admin_homepage_section_delete(section_id):
    db = get_db()
    db.execute('DELETE FROM homepage_sections WHERE id = ?', (section_id,))
    db.commit()
    flash('Section supprimée.', 'success')
    return redirect(url_for('admin_homepage'))


@app.route('/admin/homepage/action', methods=['POST'])
@admin_required
def admin_homepage_action():
    db = get_db()
    data = request.get_json() or {}
    action = data.get('action')
    try:
        if action == 'add_product':
            section_id = int(data.get('section_id'))
            product_id = int(data.get('product_id'))
            # determine next position
            cur = db.execute('SELECT MAX(position) AS m FROM homepage_section_products WHERE section_id=?', (section_id,)).fetchone()
            next_pos = (cur['m'] or 0) + 1
            db.execute('INSERT OR IGNORE INTO homepage_section_products(section_id, product_id, position) VALUES (?,?,?)', (section_id, product_id, next_pos))
            db.commit()
            return jsonify({'ok': True})

        if action == 'remove_product':
            section_id = int(data.get('section_id'))
            product_id = int(data.get('product_id'))
            db.execute('DELETE FROM homepage_section_products WHERE section_id=? AND product_id=?', (section_id, product_id))
            db.commit()
            return jsonify({'ok': True})

        if action == 'reorder':
            section_id = int(data.get('section_id'))
            product_ids = data.get('product_ids') or []
            for pos, pid in enumerate(product_ids):
                db.execute('UPDATE homepage_section_products SET position=? WHERE section_id=? AND product_id=?', (pos, section_id, int(pid)))
            db.commit()
            return jsonify({'ok': True})

        if action == 'create_section':
            title = data.get('title', '').strip()[:200]
            subtitle = data.get('subtitle', '').strip()[:400]
            sort_order = int(data.get('sort_order') or 0)
            max_products = int(data.get('max_products') or 0)
            slug = slugify(title)
            # ensure unique slug
            base = slug
            i = 1
            while db.execute('SELECT id FROM homepage_sections WHERE slug=?', (slug,)).fetchone():
                slug = f"{base}-{i}"
                i += 1
            db.execute('INSERT INTO homepage_sections(slug,title,subtitle,sort_order,max_products) VALUES (?,?,?,?,?)', (slug, title, subtitle, sort_order, max_products))
            db.commit()
            return jsonify({'ok': True})

        if action == 'edit_section':
            section_id = int(data.get('section_id'))
            title = data.get('title', '').strip()[:200]
            subtitle = data.get('subtitle', '').strip()[:400]
            sort_order = int(data.get('sort_order') or 0)
            max_products = int(data.get('max_products') or 0)
            db.execute('UPDATE homepage_sections SET title=?, subtitle=?, sort_order=?, max_products=? WHERE id=?', (title, subtitle, sort_order, max_products, section_id))
            db.commit()
            return jsonify({'ok': True})

        if action == 'delete_section':
            section_id = int(data.get('section_id'))
            db.execute('DELETE FROM homepage_sections WHERE id=?', (section_id,))
            db.commit()
            return jsonify({'ok': True})

    except Exception as e:
        db.rollback()
        return jsonify({'ok': False, 'error': str(e)}), 400

    return jsonify({'ok': False, 'error': 'unknown action'}), 400

@app.route("/admin/statistics")
@admin_required
def admin_statistics():
    db = get_db()
    total_revenue = db.execute("SELECT COALESCE(SUM(total_eur),0) AS total FROM orders").fetchone()["total"]
    total_orders = db.execute("SELECT COUNT(*) AS count FROM orders").fetchone()["count"]
    total_products = db.execute("SELECT COUNT(*) AS count FROM products").fetchone()["count"]
    total_customers = db.execute("SELECT COUNT(*) AS count FROM users WHERE role='customer'").fetchone()["count"]
    pending_orders = db.execute("SELECT COUNT(*) AS count FROM orders WHERE LOWER(status)='pending'").fetchone()["count"]
    delivered_orders = db.execute("SELECT COUNT(*) AS count FROM orders WHERE LOWER(status)='delivered'").fetchone()["count"]
    shipping_city_count = db.execute("SELECT COUNT(*) AS count FROM shipping_cities").fetchone()["count"]
    revenue_series = build_series(db, "30d")
    order_series = build_series(db, "30d")
    return render_template(
        "admin_statistics.html",
        total_revenue=total_revenue,
        total_orders=total_orders,
        total_products=total_products,
        total_customers=total_customers,
        pending_orders=pending_orders,
        delivered_orders=delivered_orders,
        shipping_city_count=shipping_city_count,
        revenue_series=revenue_series,
        order_series=order_series,
    )

@app.route("/admin/users", methods=["GET", "POST"])
@ceo_required
def admin_users():
    db = get_db()
    q = request.args.get("q", "").strip()
    filter_type = request.args.get("filter", "all")
    view_user_id = request.args.get("view", type=int)
    edit_user_id = request.args.get("edit", type=int)
    current = current_user()

    can_assign_ceo_role = is_permanent_ceo(current)

    if request.method == "POST":
        action = request.form.get("action", "add")
        if action == "add":
            email = request.form.get("email", "").strip().lower()
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")
            full_name = request.form.get("full_name", "").strip()
            phone = request.form.get("phone", "").strip()
            requested_role = request.form.get("role", ROLE_CUSTOMER)
            role = normalize_role_value(requested_role)
            if role not in ROLE_HIERARCHY:
                role = ROLE_CUSTOMER
            if role in {ROLE_CEO, ROLE_SUPER_CEO} and not can_assign_ceo_role:
                flash("Seul l'utilisateur goldaura peut attribuer le rôle CEO.", "error")
            elif not can_assign_role(current, role):
                flash("Vous n'avez pas l'autorisation d'assigner ce rôle.", "error")
            elif not email or not username or not password:
                flash("Email, nom d'utilisateur et mot de passe sont requis.", "error")
            else:
                try:
                    db.execute(
                        "INSERT INTO users(email,username,password_hash,full_name,phone,role,is_admin,is_active) VALUES (?,?,?,?,?,?,?,1)",
                        (
                            email,
                            username,
                            generate_password_hash(password),
                            full_name,
                            phone,
                            role,
                            1 if role in {ROLE_ADMINISTRATOR, ROLE_CEO, ROLE_SUPER_CEO} else 0,
                        ),
                    )
                    db.commit()
                    flash("Utilisateur ajouté.", "success")
                except sqlite3.IntegrityError:
                    flash("Email ou nom d'utilisateur déjà utilisé.", "error")
        elif action == "edit":
            uid = request.form.get("user_id", type=int)
            if not uid:
                flash("Utilisateur introuvable.", "error")
            else:
                user = db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
                if not user:
                    flash("Utilisateur introuvable.", "error")
                elif is_super_ceo(user) and not is_super_ceo(current):
                    flash("Vous ne pouvez pas modifier le Super CEO.", "error")
                else:
                    email = request.form.get("email", "").strip().lower()
                    username = request.form.get("username", "").strip()
                    full_name = request.form.get("full_name", "").strip()
                    phone = request.form.get("phone", "").strip()
                    password = request.form.get("password", "")
                    requested_role = request.form.get("role", user["role"])
                    new_role = normalize_role_value(requested_role)
                    if new_role not in ROLE_HIERARCHY:
                        new_role = ROLE_CUSTOMER
                    if not email or not username:
                        flash("Email et nom d'utilisateur sont requis.", "error")
                    elif new_role in {ROLE_CEO, ROLE_SUPER_CEO} and not can_assign_ceo_role:
                        flash("Seul l'utilisateur goldaura peut attribuer le rôle CEO.", "error")
                    elif not can_change_user_role(current, user, new_role):
                        flash("Vous ne pouvez pas attribuer ce rôle.", "error")
                    else:
                        try:
                            if password:
                                db.execute(
                                    "UPDATE users SET email=?, username=?, full_name=?, phone=?, password_hash=?, role=?, is_admin=? WHERE id=?",
                                    (
                                        email,
                                        username,
                                        full_name,
                                        phone,
                                        generate_password_hash(password),
                                        new_role,
                                        1 if new_role in {ROLE_ADMINISTRATOR, ROLE_CEO, ROLE_SUPER_CEO} else 0,
                                        uid,
                                    ),
                                )
                            else:
                                db.execute(
                                    "UPDATE users SET email=?, username=?, full_name=?, phone=?, role=?, is_admin=? WHERE id=?",
                                    (
                                        email,
                                        username,
                                        full_name,
                                        phone,
                                        new_role,
                                        1 if new_role in {ROLE_ADMINISTRATOR, ROLE_CEO, ROLE_SUPER_CEO} else 0,
                                        uid,
                                    ),
                                )
                            if user["role"] != new_role:
                                log_audit(current, user, user["role"], new_role, "Role updated", request.remote_addr)
                            db.commit()
                            flash("Profil utilisateur mis à jour.", "success")
                        except sqlite3.IntegrityError:
                            flash("Email ou nom d'utilisateur déjà utilisé.", "error")
        elif action == "toggle_admin":
            uid = request.form.get("user_id", type=int)
            if current and current["id"] == uid:
                flash("Vous ne pouvez pas modifier votre propre rôle ici.", "error")
            else:
                user = db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
                if not user:
                    flash("Utilisateur introuvable.", "error")
                elif is_super_ceo(user) and not is_super_ceo(current):
                    flash("Le rôle du Super CEO ne peut pas être modifié.", "error")
                else:
                    target_role = ROLE_ADMINISTRATOR if user["role"] == ROLE_CUSTOMER else ROLE_CUSTOMER
                    if not can_change_user_role(current, user, target_role):
                        flash("Action non autorisée.", "error")
                    else:
                        db.execute(
                            "UPDATE users SET role=?, is_admin=? WHERE id=?",
                            (target_role, 1 if target_role in {ROLE_ADMINISTRATOR, ROLE_CEO, ROLE_SUPER_CEO} else 0, uid),
                        )
                        log_audit(current, user, user["role"], target_role, "Role toggle", request.remote_addr)
                        db.commit()
                        flash("Rôle utilisateur mis à jour.", "success")
        elif action == "toggle_status":
            uid = request.form.get("user_id", type=int)
            user = db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
            if not user:
                flash("Utilisateur introuvable.", "error")
            elif is_super_ceo(user) and not is_super_ceo(current):
                flash("Le Super CEO ne peut pas être désactivé.", "error")
            elif current and current["id"] == uid:
                flash("Vous ne pouvez pas modifier votre propre statut.", "error")
            else:
                db.execute(
                    "UPDATE users SET is_active=? WHERE id=?",
                    (0 if user["is_active"] else 1, uid),
                )
                db.commit()
                flash("Statut de compte mis à jour.", "success")
        elif action == "delete":
            uid = request.form.get("user_id", type=int)
            user = db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
            if not user:
                flash("Utilisateur introuvable.", "error")
            elif is_super_ceo(user):
                flash("Le Super CEO ne peut pas être supprimé.", "error")
            elif current and current["id"] == uid:
                flash("Vous ne pouvez pas supprimer votre propre compte.", "error")
            elif not can_manage_user(current, user):
                flash("Action non autorisée.", "error")
            else:
                order_count = db.execute("SELECT COUNT(*) AS count FROM orders WHERE user_id=?", (uid,)).fetchone()["count"]
                if order_count > 0:
                    flash("Impossible de supprimer un utilisateur ayant des commandes.", "error")
                else:
                    db.execute("DELETE FROM users WHERE id=?", (uid,))
                    db.commit()
                    flash("Utilisateur supprimé.", "success")
        return redirect(url_for("admin_users", q=request.form.get("q", "").strip(), filter=request.form.get("filter", "all")))

    clauses = []
    args = []
    if q:
        clauses.append("(email LIKE ? OR username LIKE ? OR full_name LIKE ? OR phone LIKE ?)")
        args.extend([f"%{q}%", f"%{q}%", f"%{q}%", f"%{q}%"])
    if filter_type == "administrators":
        clauses.append("role!='customer'")
    elif filter_type == "customers":
        clauses.append("role='customer'")
    elif filter_type == "active":
        clauses.append("COALESCE(is_active,1)=1")
    elif filter_type == "disabled":
        clauses.append("COALESCE(is_active,1)=0")

    sql = "SELECT * FROM users"
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY created_at DESC"
    users = db.execute(sql, args).fetchall()
    administrators = [u for u in users if u["role"] != ROLE_CUSTOMER]
    customers = [u for u in users if u["role"] == ROLE_CUSTOMER]
    active_user_count = sum(1 for u in users if u["is_active"])

    view_user = None
    edit_user = None
    if view_user_id:
        view_user = db.execute("SELECT * FROM users WHERE id=?", (view_user_id,)).fetchone()
    if edit_user_id:
        edit_user = db.execute("SELECT * FROM users WHERE id=?", (edit_user_id,)).fetchone()

    return render_template(
        "admin_users.html",
        users=users,
        administrators=administrators,
        customers=customers,
        q=q,
        filter_type=filter_type,
        view_user=view_user,
        edit_user=edit_user,
        administrator_count=len(administrators),
        customer_count=len(customers),
        active_user_count=active_user_count,
        current_user=current_user(),
        can_assign_ceo_role=can_assign_ceo_role,
    )

@app.route("/admin/settings", methods=["GET", "POST"])
@ceo_required
def admin_settings():
    db = get_db()
    if request.method == "POST":
        try:
            form = request.form
            action = form.get("action", "save_settings")
            if action == "backup_save":
                return _download_database_backup()
            if action == "backup_restore":
                try:
                    _restore_database_backup(request.files.get("restore_backup_file"))
                    flash("Restauration terminée. Redémarrage requis pour appliquer les modifications.", "success")
                except ValueError as exc:
                    flash(str(exc), "error")
                return redirect(url_for("admin_settings"))
            if action == "backup_export_products":
                return _export_products_csv()
            if action == "backup_import_products":
                try:
                    created, updated, errors = _import_products_csv(request.files.get("import_products_file"))
                    message = f"Produits importés : {created}, mis à jour : {updated}."
                    if errors:
                        message += " Erreurs : " + " | ".join(errors[:5])
                    flash(message, "success" if not errors else "warning")
                except ValueError as exc:
                    flash(str(exc), "error")
                return redirect(url_for("admin_settings"))
            if action == "backup_export_customers":
                return _export_customers_csv()
            if action == "backup_export_orders":
                return _export_orders_csv()
            if action == "smtp_test":
                smtp_shop_email = form.get("smtp_shop_email", "").strip()
                smtp_host = form.get("smtp_host", "").strip()
                smtp_port = _coerce_int(form.get("smtp_port", "587").strip(), 587)
                smtp_username = form.get("smtp_username", "").strip()
                smtp_password = form.get("smtp_password", "").strip()
                smtp_sender = form.get("smtp_sender", "GOLD Aura").strip()

                if not smtp_shop_email:
                    flash("L'email de la boutique est requis pour le test SMTP.", "error")
                    return render_template("admin_settings.html", settings=get_settings())

                cfg = {
                    "host": smtp_host,
                    "port": smtp_port,
                    "user": smtp_username,
                    "password": smtp_password,
                    "use_ssl": smtp_port == 465,
                    "starttls": smtp_port != 465,
                    "from_email": smtp_shop_email,
                    "from_name": smtp_sender or "GOLD Aura",
                }
                success, error_message = send_smtp_message(
                    cfg,
                    smtp_shop_email,
                    "Test de configuration SMTP GOLD Aura",
                    "Ceci est un message de test pour vérifier la configuration SMTP de votre boutique."
                )
                if success:
                    flash("Email de test envoyé avec succès.", "success")
                else:
                    flash(f"Échec de l'envoi du test SMTP : {error_message}", "error")
                current_settings = get_settings()
                preview_settings = {**current_settings}
                preview_settings.update({
                    "smtp_shop_email": smtp_shop_email,
                    "smtp_host": smtp_host,
                    "smtp_port": smtp_port,
                    "smtp_username": smtp_username,
                    "smtp_password": smtp_password,
                    "smtp_sender": smtp_sender,
                })
                return render_template("admin_settings.html", settings=preview_settings)

            upload_paths = {}
            for field_name in ("shop_logo", "shop_favicon", "login_background", "admin_logo", "product_default_image"):
                upload = request.files.get(field_name)
                if upload and upload.filename:
                    target_dir = os.path.join(APP_DIR, "static", "uploads", "settings")
                    saved = save_media_upload(upload, ALLOWED_IMAGE_EXTENSIONS, target_dir=target_dir, max_size=MAX_IMAGE_SIZE)
                    if saved is None:
                        flash("Format d'image non autorisé ou taille invalide.", "error")
                        return render_template("admin_settings.html", settings=get_settings())
                    upload_paths[field_name] = saved
                else:
                    upload_paths[field_name] = None

            threshold_raw = form.get("shipping_threshold_eur", "").strip()
            fee_raw = form.get("shipping_fee_eur", "").strip()
            unknown_fee_raw = form.get("shipping_unknown_city_fee", "").strip()
            city_pricing_checked = _coerce_bool(form.get("shipping_city_pricing"), default=False)
            checkout_guest = _coerce_bool(form.get("checkout_guest"), default=False)
            checkout_require_account = _coerce_bool(form.get("checkout_require_account"), default=False)
            checkout_cash_on_delivery = _coerce_bool(form.get("checkout_cash_on_delivery"), default=False)
            checkout_bank_transfer = _coerce_bool(form.get("checkout_bank_transfer"), default=False)
            security_2fa = _coerce_bool(form.get("security_2fa"), default=False)
            notification_new_order = _coerce_bool(form.get("notification_new_order"), default=False)
            notification_cancelled_order = _coerce_bool(form.get("notification_cancelled_order"), default=False)
            notification_low_stock = _coerce_bool(form.get("notification_low_stock"), default=False)
            notification_new_customer = _coerce_bool(form.get("notification_new_customer"), default=False)
            notification_login_failure = _coerce_bool(form.get("notification_login_failure"), default=False)
            product_stock_management = _coerce_bool(form.get("product_stock_management"), default=False)
            product_out_of_stock = _coerce_bool(form.get("product_out_of_stock"), default=False)
            maintenance_mode_enabled = _coerce_bool(form.get("maintenance_mode_enabled"), default=False)
            maintenance_message = form.get("maintenance_message", "").strip()
            maintenance_end_at_raw = form.get("maintenance_end_at", "").strip()
            maintenance_end_at = maintenance_end_at_raw or ""
            if maintenance_end_at:
                try:
                    datetime.fromisoformat(maintenance_end_at)
                except ValueError:
                    flash("Date/heure de réouverture invalide. Utilisez un format valide.", "error")
                    return render_template("admin_settings.html", settings=get_settings())
            if not threshold_raw or not fee_raw:
                flash("Les valeurs de livraison sont requises.", "error")
                return render_template("admin_settings.html", settings=get_settings())

            try:
                shipping_threshold = int(threshold_raw)
                shipping_fee = int(fee_raw)
                shipping_unknown_city_fee = int(unknown_fee_raw) if unknown_fee_raw else shipping_fee
            except ValueError as exc:
                raise ValueError(str(exc)) from exc

            shop_name = form.get("shop_name", "").strip()
            shop_email = form.get("shop_email", "").strip()
            shop_phone = form.get("shop_phone", "").strip()
            shop_whatsapp = form.get("shop_whatsapp", "").strip()
            shop_address = form.get("shop_address", "").strip()
            shop_currency = form.get("shop_currency", "DH").strip()
            shop_timezone = form.get("shop_timezone", "Africa/Casablanca").strip()
            shop_language = form.get("shop_language", "fr").strip()
            instagram_url = form.get("instagram_url", "").strip()
            if instagram_url and not _is_valid_url(instagram_url):
                flash("Instagram URL invalide. Utilisez un lien commençant par http:// ou https://", "error")
                return render_template("admin_settings.html", settings=get_settings())
            theme_primary = form.get("theme_primary", "#d4af37").strip()
            theme_secondary = form.get("theme_secondary", "#111111").strip()
            theme_admin = form.get("theme_admin", "clair").strip()
            checkout_min_amount = _coerce_int(form.get("checkout_min_amount", "0").strip(), 0)
            shipping_delay = form.get("shipping_delay", "").strip()
            security_password = form.get("security_password", "").strip()
            security_username = form.get("security_username", "").strip()
            security_session_timeout = _coerce_int(form.get("security_session_timeout", "60").strip(), 60)
            smtp_shop_email = form.get("smtp_shop_email", "").strip()
            smtp_host = form.get("smtp_host", "").strip()
            smtp_port = _coerce_int(form.get("smtp_port", "587").strip(), 587)
            smtp_username = form.get("smtp_username", "").strip()
            smtp_password = form.get("smtp_password", "").strip()
            smtp_sender = form.get("smtp_sender", "GOLD Aura").strip()
            product_default_stock = _coerce_int(form.get("product_default_stock", "25").strip(), 25)

            checkout_guest_flag = 1 if checkout_guest else 0
            checkout_require_account_flag = 1 if checkout_require_account else 0
            checkout_cash_on_delivery_flag = 1 if checkout_cash_on_delivery else 0
            checkout_bank_transfer_flag = 1 if checkout_bank_transfer else 0
            security_2fa_flag = 1 if security_2fa else 0
            notification_new_order_flag = 1 if notification_new_order else 0
            notification_cancelled_order_flag = 1 if notification_cancelled_order else 0
            notification_low_stock_flag = 1 if notification_low_stock else 0
            notification_new_customer_flag = 1 if notification_new_customer else 0
            notification_login_failure_flag = 1 if notification_login_failure else 0
            product_stock_management_flag = 1 if product_stock_management else 0
            product_out_of_stock_flag = 1 if product_out_of_stock else 0

            existing = db.execute("SELECT id FROM settings LIMIT 1").fetchone()
            if existing:
                db.execute(
                    "UPDATE settings SET shop_name=?, shop_logo=COALESCE(?, shop_logo), shop_favicon=COALESCE(?, shop_favicon), shop_email=?, shop_phone=?, shop_whatsapp=?, shop_address=?, shop_currency=?, shop_timezone=?, shop_language=?, theme_primary=?, theme_secondary=?, theme_admin=?, login_background=COALESCE(?, login_background), admin_logo=COALESCE(?, admin_logo), checkout_guest=?, checkout_require_account=?, checkout_cash_on_delivery=?, checkout_bank_transfer=?, checkout_min_amount=?, shipping_threshold_eur=?, shipping_fee_eur=?, shipping_city_pricing=?, shipping_unknown_city_fee=?, shipping_delay=?, security_password=?, security_username=?, security_2fa=?, security_session_timeout=?, smtp_shop_email=?, smtp_host=?, smtp_port=?, smtp_username=?, smtp_password=?, smtp_sender=?, instagram_url=?, maintenance_mode_enabled=?, maintenance_message=?, maintenance_end_at=?, notification_new_order=?, notification_cancelled_order=?, notification_low_stock=?, notification_new_customer=?, notification_login_failure=?, product_default_stock=?, product_stock_management=?, product_out_of_stock=?, product_default_image=COALESCE(?, product_default_image) WHERE id=?",
                    (
                        shop_name,
                        upload_paths["shop_logo"],
                        upload_paths["shop_favicon"],
                        shop_email,
                        shop_phone,
                        shop_whatsapp,
                        shop_address,
                        shop_currency,
                        shop_timezone,
                        shop_language,
                        theme_primary,
                        theme_secondary,
                        theme_admin,
                        upload_paths["login_background"],
                        upload_paths["admin_logo"],
                        checkout_guest_flag,
                        checkout_require_account_flag,
                        checkout_cash_on_delivery_flag,
                        checkout_bank_transfer_flag,
                        checkout_min_amount,
                        shipping_threshold,
                        shipping_fee,
                        1 if city_pricing_checked else 0,
                        shipping_unknown_city_fee,
                        shipping_delay,
                        security_password,
                        security_username,
                        security_2fa_flag,
                        security_session_timeout,
                        smtp_shop_email,
                        smtp_host,
                        smtp_port,
                        smtp_username,
                        smtp_password,
                        smtp_sender,
                        instagram_url,
                        1 if maintenance_mode_enabled else 0,
                        maintenance_message,
                        maintenance_end_at,
                        notification_new_order_flag,
                        notification_cancelled_order_flag,
                        notification_low_stock_flag,
                        notification_new_customer_flag,
                        notification_login_failure_flag,
                        product_default_stock,
                        product_stock_management_flag,
                        product_out_of_stock_flag,
                        upload_paths["product_default_image"],
                        existing["id"],
                    ),
                )
            else:
                db.execute(
                    "INSERT INTO settings(shop_name, shop_logo, shop_favicon, shop_email, shop_phone, shop_whatsapp, shop_address, shop_currency, shop_timezone, shop_language, theme_primary, theme_secondary, theme_admin, login_background, admin_logo, checkout_guest, checkout_require_account, checkout_cash_on_delivery, checkout_bank_transfer, checkout_min_amount, shipping_threshold_eur, shipping_fee_eur, shipping_city_pricing, shipping_unknown_city_fee, shipping_delay, security_password, security_username, security_2fa, security_session_timeout, smtp_shop_email, smtp_host, smtp_port, smtp_username, smtp_password, smtp_sender, instagram_url, maintenance_mode_enabled, maintenance_message, maintenance_end_at, notification_new_order, notification_cancelled_order, notification_low_stock, notification_new_customer, notification_login_failure, product_default_stock, product_stock_management, product_out_of_stock, product_default_image) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        shop_name,
                        upload_paths["shop_logo"] or "",
                        upload_paths["shop_favicon"] or "",
                        shop_email,
                        shop_phone,
                        shop_whatsapp,
                        shop_address,
                        shop_currency,
                        shop_timezone,
                        shop_language,
                        theme_primary,
                        theme_secondary,
                        theme_admin,
                        upload_paths["login_background"] or "",
                        upload_paths["admin_logo"] or "",
                        checkout_guest_flag,
                        checkout_require_account_flag,
                        checkout_cash_on_delivery_flag,
                        checkout_bank_transfer_flag,
                        checkout_min_amount,
                        shipping_threshold,
                        shipping_fee,
                        1 if city_pricing_checked else 0,
                        shipping_unknown_city_fee,
                        shipping_delay,
                        security_password,
                        security_username,
                        security_2fa_flag,
                        security_session_timeout,
                        smtp_shop_email,
                        smtp_host,
                        smtp_port,
                        smtp_username,
                        smtp_password,
                        smtp_sender,
                        instagram_url,
                        1 if maintenance_mode_enabled else 0,
                        maintenance_message,
                        maintenance_end_at,
                        notification_new_order_flag,
                        notification_cancelled_order_flag,
                        notification_low_stock_flag,
                        notification_new_customer_flag,
                        notification_login_failure_flag,
                        product_default_stock,
                        product_stock_management_flag,
                        product_out_of_stock_flag,
                        upload_paths["product_default_image"] or "",
                    ),
                )
            db.commit()
            flash("Paramètres enregistrés avec succès.", "success")
            return redirect(url_for("admin_settings"))
        except ValueError as exc:
            db.rollback()
            flash(f"Valeur invalide : {exc}", "error")
            app.logger.exception("Invalid settings payload")
            return render_template("admin_settings.html", settings=get_settings())
        except sqlite3.Error as exc:
            db.rollback()
            flash(f"Erreur de base de données : {exc}", "error")
            app.logger.exception("Failed to save settings")
            return render_template("admin_settings.html", settings=get_settings())
        except Exception as exc:
            db.rollback()
            flash(f"Erreur lors de l'enregistrement : {exc}", "error")
            app.logger.exception("Failed to save settings")
            return render_template("admin_settings.html", settings=get_settings())

    return render_template("admin_settings.html", settings=get_settings())

@app.route("/admin/categories", methods=["GET", "POST"])
@admin_required
def admin_categories():
    db = get_db()
    query = request.args.get("q", "").strip()

    if request.method == "POST":
        action = request.form.get("action", "create")
        if action == "create":
            name = request.form.get("name", "").strip()
            if not name:
                flash("Le nom de la catégorie est requis.", "error")
            else:
                try:
                    db.execute("INSERT INTO categories(name) VALUES (?)", (name,))
                    db.commit()
                    flash("Catégorie ajoutée.", "success")
                except sqlite3.IntegrityError:
                    flash("Cette catégorie existe déjà.", "error")
        elif action == "edit":
            cid = request.form.get("category_id")
            name = request.form.get("name", "").strip()
            if cid and name:
                try:
                    db.execute("UPDATE categories SET name=? WHERE id=?", (name, int(cid)))
                    db.commit()
                    flash("Catégorie mise à jour.", "success")
                except sqlite3.IntegrityError:
                    flash("Cette catégorie existe déjà.", "error")
            else:
                flash("Nom de catégorie invalide.", "error")
        elif action == "delete":
            cid = int(request.form.get("category_id", "0"))
            if not cid:
                flash("Catégorie introuvable.", "error")
            else:
                product_count = db.execute("SELECT COUNT(*) AS count FROM products WHERE category_id=?", (cid,)).fetchone()["count"]
                if product_count > 0:
                    if request.form.get("move_to_category_id"):
                        target_id = int(request.form.get("move_to_category_id"))
                        target = db.execute("SELECT * FROM categories WHERE id=?", (target_id,)).fetchone()
                        if target and target_id != cid:
                            db.execute("UPDATE products SET category_id=?, category=? WHERE category_id=?", (target_id, target["name"], cid))
                            db.execute("DELETE FROM categories WHERE id=?", (cid,))
                            db.commit()
                            flash("Produits déplacés et catégorie supprimée.", "success")
                        else:
                            flash("Catégorie de destination invalide.", "error")
                    elif request.form.get("delete_anyway") == "1":
                        db.execute("UPDATE products SET category_id=NULL, category='' WHERE category_id=?", (cid,))
                        db.execute("DELETE FROM categories WHERE id=?", (cid,))
                        db.commit()
                        flash("Catégorie supprimée. Les produits associés ont été détachés.", "success")
                    else:
                        warning_category = db.execute("SELECT * FROM categories WHERE id=?", (cid,)).fetchone()
                        categories = get_categories(db)
                        if query:
                            categories = [c for c in categories if query.lower() in c["name"].lower()]
                        return render_template("admin_categories.html", categories=categories, warning_category=warning_category, product_count=product_count, q=query)
                else:
                    db.execute("DELETE FROM categories WHERE id=?", (cid,))
                    db.commit()
                    flash("Catégorie supprimée.", "success")
        return redirect(url_for("admin_categories", q=query))

    categories = get_categories(db)
    if query:
        categories = [c for c in categories if query.lower() in c["name"].lower()]
    return render_template("admin_categories.html", categories=categories, q=query)

@app.route("/admin/users/add", methods=["POST"])
@ceo_required
def admin_users_add():
    current = current_user()
    email = request.form.get("email", "").strip().lower()
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    full_name = request.form.get("full_name", "").strip()
    phone = request.form.get("phone", "").strip()
    requested_role = request.form.get("role", ROLE_CUSTOMER)
    role = normalize_role_value(requested_role)
    if role not in ROLE_HIERARCHY:
        role = ROLE_CUSTOMER
    if role in {ROLE_CEO, ROLE_SUPER_CEO} and not is_permanent_ceo(current):
        flash("Seul l'utilisateur goldaura peut attribuer le rôle CEO.", "error")
        return redirect(url_for("admin_users"))
    if not can_assign_role(current, role):
        flash("Vous n'avez pas l'autorisation d'assigner ce rôle.", "error")
        return redirect(url_for("admin_users"))
    if not email or not username or not password:
        flash("Email, nom d'utilisateur et mot de passe sont requis.", "error")
        return redirect(url_for("admin_users"))
    try:
        db = get_db()
        db.execute(
            "INSERT INTO users(email,username,password_hash,full_name,phone,role,is_admin,is_active) VALUES (?,?,?,?,?,?,?,1)",
            (
                email,
                username,
                generate_password_hash(password),
                full_name,
                phone,
                role,
                1 if role in {ROLE_ADMINISTRATOR, ROLE_CEO, ROLE_SUPER_CEO} else 0,
            ),
        )
        db.commit()
        flash("Utilisateur ajouté.", "success")
    except sqlite3.IntegrityError:
        flash("Email ou nom d'utilisateur déjà utilisé.", "error")
    return redirect(url_for("admin_users"))

@app.route("/admin/users/<int:uid>/edit", methods=["POST"])
@ceo_required
def admin_users_edit(uid):
    current = current_user()
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not user:
        flash("Utilisateur introuvable.", "error")
        return redirect(url_for("admin_users"))
    if is_super_ceo(user) and not is_super_ceo(current):
        flash("Vous ne pouvez pas modifier le Super CEO.", "error")
        return redirect(url_for("admin_users"))
    email = request.form.get("email", "").strip().lower()
    username = request.form.get("username", "").strip()
    full_name = request.form.get("full_name", "").strip()
    phone = request.form.get("phone", "").strip()
    password = request.form.get("password", "")
    requested_role = request.form.get("role", user["role"])
    role = normalize_role_value(requested_role)
    if role not in ROLE_HIERARCHY:
        role = ROLE_CUSTOMER
    if not email or not username:
        flash("Email et nom d'utilisateur sont requis.", "error")
        return redirect(url_for("admin_users", edit=uid))
    if role in {ROLE_CEO, ROLE_SUPER_CEO} and not is_permanent_ceo(current):
        flash("Seul l'utilisateur goldaura peut attribuer le rôle CEO.", "error")
        return redirect(url_for("admin_users", edit=uid))
    if not can_change_user_role(current, user, role):
        flash("Vous ne pouvez pas attribuer ce rôle.", "error")
        return redirect(url_for("admin_users", edit=uid))
    try:
        phone_value = normalize_phone_value(phone) if phone else ''
        if password:
            db.execute(
                "UPDATE users SET email=?, username=?, full_name=?, phone=?, password_hash=?, role=?, is_admin=? WHERE id=?",
                (
                    email,
                    username,
                    full_name,
                    phone_value,
                    generate_password_hash(password),
                    role,
                    1 if role in {ROLE_ADMINISTRATOR, ROLE_CEO, ROLE_SUPER_CEO} else 0,
                    uid,
                ),
            )
        else:
            db.execute(
                "UPDATE users SET email=?, username=?, full_name=?, phone=?, role=?, is_admin=? WHERE id=?",
                (
                    email,
                    username,
                    full_name,
                    phone_value,
                    role,
                    1 if role in {ROLE_ADMINISTRATOR, ROLE_CEO, ROLE_SUPER_CEO} else 0,
                    uid,
                ),
            )
        db.commit()
        flash("Profil utilisateur mis à jour.", "success")
    except sqlite3.IntegrityError:
        flash("Email ou nom d'utilisateur déjà utilisé.", "error")
    return redirect(url_for("admin_users", edit=uid))

@app.route("/admin/users/<int:uid>/toggle-admin", methods=["POST"])
@ceo_required
def admin_users_toggle_admin(uid):
    current = current_user()
    if current and current["id"] == uid:
        flash("Vous ne pouvez pas modifier votre propre rôle ici.", "error")
        return redirect(url_for("admin_users"))
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not user:
        flash("Utilisateur introuvable.", "error")
        return redirect(url_for("admin_users"))
    if is_super_ceo(user) and not is_super_ceo(current):
        flash("Le rôle du Super CEO ne peut pas être modifié.", "error")
        return redirect(url_for("admin_users"))
    target_role = ROLE_ADMINISTRATOR if user["role"] == ROLE_CUSTOMER else ROLE_CUSTOMER
    if not can_change_user_role(current, user, target_role):
        flash("Action non autorisée.", "error")
        return redirect(url_for("admin_users"))
    db.execute(
        "UPDATE users SET role=?, is_admin=? WHERE id=?",
        (target_role, 1 if target_role in {ROLE_ADMINISTRATOR, ROLE_CEO, ROLE_SUPER_CEO} else 0, uid),
    )
    db.commit()
    flash("Rôle utilisateur mis à jour.", "success")
    return redirect(url_for("admin_users"))

@app.route("/admin/users/<int:uid>/toggle-status", methods=["POST"])
@ceo_required
def admin_users_toggle_status(uid):
    current = current_user()
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not user:
        flash("Utilisateur introuvable.", "error")
    elif is_super_ceo(user) and not is_super_ceo(current):
        flash("Le Super CEO ne peut pas être désactivé.", "error")
    elif current and current["id"] == uid:
        flash("Vous ne pouvez pas modifier votre propre statut.", "error")
    elif not can_manage_user(current, user):
        flash("Action non autorisée.", "error")
    else:
        db.execute("UPDATE users SET is_active=? WHERE id=?", (0 if user["is_active"] else 1, uid))
        db.commit()
        flash("Statut de compte mis à jour.", "success")
    return redirect(url_for("admin_users"))

@app.route("/admin/users/<int:uid>/delete", methods=["POST"])
@ceo_required
def admin_users_delete(uid):
    try:
        current = current_user()
        db = get_db()
        user = db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
        if not user:
            flash("Utilisateur introuvable.", "error")
            return redirect(url_for("admin_users"))
        if is_super_ceo(user) and not is_super_ceo(current):
            flash("Le Super CEO ne peut pas être supprimé.", "error")
            return redirect(url_for("admin_users"))
        if current and current["id"] == uid:
            flash("Vous ne pouvez pas supprimer votre propre compte.", "error")
            return redirect(url_for("admin_users"))
        if not can_manage_user(current, user):
            flash("Action non autorisée.", "error")
            return redirect(url_for("admin_users"))
        order_count = db.execute("SELECT COUNT(*) AS count FROM orders WHERE user_id=?", (uid,)).fetchone()["count"]
        if order_count > 0:
            flash("Impossible de supprimer un utilisateur ayant des commandes.", "error")
            return redirect(url_for("admin_users"))
        db.execute("DELETE FROM users WHERE id=?", (uid,))
        db.commit()
        flash("Utilisateur supprimé.", "success")
        return redirect(url_for("admin_users"))
    except Exception as e:
        app.logger.exception(e)
        flash(str(e), "danger")
        return redirect(request.referrer or url_for("admin_users"))

@app.route("/history")
@admin_required
def history():
    db = get_db()
    q = request.args.get("q", "").strip()
    status = request.args.get("status", "all")
    payment_method = request.args.get("payment_method", "all")
    payment_status = request.args.get("payment_status", "all")
    date_from = request.args.get("date_from", "")
    date_to = request.args.get("date_to", "")

    sql = (
        "SELECT o.*, u.username AS user_username, "
        "MIN(oi.product_name) AS product_name, MIN(p.image) AS product_image "
        "FROM orders o "
        "LEFT JOIN users u ON o.user_id=u.id "
        "LEFT JOIN order_items oi ON oi.order_id=o.id "
        "LEFT JOIN products p ON p.id = oi.product_id "
    )
    clauses = []
    args = []
    if q:
        clauses.append("(o.id=? OR o.full_name LIKE ? OR u.username LIKE ? OR o.email LIKE ? OR oi.product_name LIKE ?)")
        args.extend([q, f"%{q}%", f"%{q}%", f"%{q}%", f"%{q}%"])
    if status != "all":
        clauses.append("LOWER(o.status)=?")
        args.append(status.lower())
    if payment_method != "all":
        clauses.append("o.payment_method=?")
        args.append(payment_method)
    if payment_status != "all":
        clauses.append("LOWER(o.payment_status)=?")
        args.append(payment_status.lower())
    if date_from:
        clauses.append("o.created_at >= ?")
        args.append(date_from + " 00:00:00")
    if date_to:
        clauses.append("o.created_at <= ?")
        args.append(date_to + " 23:59:59")
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " GROUP BY o.id ORDER BY CASE WHEN LOWER(o.status)='delivered' THEN 1 ELSE 0 END ASC, o.status_updated_at DESC, o.id DESC"
    orders = db.execute(sql, args).fetchall()
    payment_methods = PAYMENT_METHOD_OPTIONS
    payment_statuses = [row["payment_status"] for row in db.execute(
        "SELECT DISTINCT payment_status FROM orders WHERE payment_status IS NOT NULL AND trim(payment_status) != ''"
    ).fetchall()]
    return render_template(
        "history.html",
        orders=orders,
        q=q,
        status=status,
        payment_method=payment_method,
        payment_status=payment_status,
        date_from=date_from,
        date_to=date_to,
        payment_methods=payment_methods,
        payment_statuses=payment_statuses,
    )

@app.route("/admin/orders/<int:oid>")
@admin_required
def admin_order_view(oid):
    db = get_db()
    order = db.execute(
        "SELECT o.*, u.username AS user_username, u.email AS user_email, u.full_name AS user_full_name "
        "FROM orders o LEFT JOIN users u ON o.user_id = u.id WHERE o.id = ?",
        (oid,),
    ).fetchone()
    if not order:
        abort(404)
    items = db.execute(
        "SELECT * FROM order_items WHERE order_id=?",
        (oid,),
    ).fetchall()
    return render_template("admin_order_view.html", order=order, items=items)

@app.route("/admin/orders/<int:oid>/status", methods=["GET", "POST"])
@admin_required
def admin_order_status(oid):
    db = get_db()
    order = db.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
    if not order:
        abort(404)
    if request.method == "POST":
        new_status = request.form.get("status", order["status"]).strip().lower()
        new_payment_status = normalize_payment_status_value(request.form.get("payment_status", order["payment_status"]))
        if new_status not in STATUS_OPTIONS:
            flash("Statut invalide.", "error")
            return redirect(url_for("admin_order_status", oid=oid))
        if new_payment_status not in PAYMENT_STATUS_OPTIONS:
            flash("Statut de paiement invalide.", "error")
            return redirect(url_for("admin_order_status", oid=oid))
        actor = current_user()
        actor_id = actor["id"] if actor is not None and hasattr(actor, "__getitem__") else None
        update_order_status(oid, new_status, new_payment_status, changed_by=actor_id, notes="Statut mis à jour depuis l'administration")
        flash("Statut de la commande et du paiement mis à jour.", "success")
        return redirect(url_for("admin_order_view", oid=oid))
    return render_template(
        "admin_order_status.html",
        order=order,
        status_options=STATUS_OPTIONS,
        payment_status_options=PAYMENT_STATUS_OPTIONS,
    )

@app.route("/admin/orders/<int:oid>/delete", methods=["POST"])
@admin_required
def admin_order_delete(oid):
    db = get_db()
    order = db.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
    if not order:
        flash("Commande introuvable.", "error")
    else:
        db.execute("DELETE FROM orders WHERE id=?", (oid,))
        db.commit()
        flash("Commande supprimée.", "success")
    return redirect(url_for("history"))

@app.route("/admin/stock/<int:pid>", methods=["POST"])
@admin_required
def admin_stock(pid):
    stock = int(request.form["stock"])
    db = get_db()
    db.execute("UPDATE products SET stock=? WHERE id=?", (stock, pid))
    db.commit()
    return redirect(url_for("admin"))

@app.route("/admin/prices", methods=["POST"])
@admin_required
def admin_prices():
    db = get_db()
    products = db.execute("SELECT id, price_eur, old_price_eur FROM products").fetchall()
    updates = []
    for p in products:
        price_key = f"price_{p['id']}"
        old_key = f"old_price_{p['id']}"
        if price_key not in request.form or old_key not in request.form:
            continue
        try:
            price_value = int(request.form[price_key].replace(",", "").replace(" ", ""))
            old_price_value = int(request.form[old_key].replace(",", "").replace(" ", ""))
        except ValueError:
            continue
        if old_price_value < price_value:
            old_price_value = price_value
        if price_value != p["price_eur"] or old_price_value != p["old_price_eur"]:
            updates.append((price_value, old_price_value, p["id"]))
    for price_value, old_price_value, pid in updates:
        db.execute(
            "UPDATE products SET price_eur=?, old_price_eur=? WHERE id=?",
            (price_value, old_price_value, pid),
        )
    if updates:
        db.commit()
        flash("Prix mis à jour.", "success")
    else:
        flash("Aucune modification de prix effectuée.", "info")
    return redirect(url_for("admin"))

@app.route("/admin/shipping")
@admin_required
def admin_shipping():
    db = get_db()
    shipping_cities = db.execute("SELECT * FROM shipping_cities ORDER BY city").fetchall()
    shipping_drafts = db.execute("SELECT * FROM shipping_drafts ORDER BY id DESC").fetchall()
    shipping_draft_by_city = {}
    new_city_drafts = []
    for draft in shipping_drafts:
        if draft["shipping_city_id"] is not None:
            if draft["shipping_city_id"] not in shipping_draft_by_city:
                shipping_draft_by_city[draft["shipping_city_id"]] = draft
        elif not draft["deleted"]:
            new_city_drafts.append(draft)

    merged_cities = []
    city_name_by_id = {}
    for city in shipping_cities:
        draft = shipping_draft_by_city.get(city["id"])
        if draft:
            merged_cities.append({
                "id": city["id"],
                "city": draft["city"],
                "fee_eur": draft["fee_eur"],
                "draft_id": draft["id"],
                "draft_deleted": bool(draft["deleted"]),
                "draft_saved": True,
                "published_city": city["city"],
                "published_fee": city["fee_eur"],
            })
        else:
            merged_cities.append({
                "id": city["id"],
                "city": city["city"],
                "fee_eur": city["fee_eur"],
                "draft_id": None,
                "draft_deleted": False,
                "draft_saved": False,
                "published_city": city["city"],
                "published_fee": city["fee_eur"],
            })
    city_name_by_id = {city["id"]: city["city"] for city in merged_cities}

    postal_codes = db.execute(
        "SELECT pc.*, sc.city AS city_name, sc.id AS shipping_city_id "
        "FROM shipping_postal_codes pc "
        "JOIN shipping_cities sc ON pc.shipping_city_id = sc.id "
        "ORDER BY sc.city, pc.postal_code"
    ).fetchall()
    postal_code_drafts = db.execute("SELECT * FROM shipping_postal_code_drafts ORDER BY id DESC").fetchall()
    postal_code_draft_by_id = {}
    new_postal_code_drafts = []
    for draft in postal_code_drafts:
        if draft["shipping_postal_code_id"] is not None:
            if draft["shipping_postal_code_id"] not in postal_code_draft_by_id:
                postal_code_draft_by_id[draft["shipping_postal_code_id"]] = draft
        elif not draft["deleted"]:
            new_postal_code_drafts.append(draft)

    merged_postal_codes = []
    for code in postal_codes:
        draft = postal_code_draft_by_id.get(code["id"])
        if draft:
            merged_postal_codes.append({
                "id": code["id"],
                "shipping_city_id": draft["shipping_city_id"] or code["shipping_city_id"],
                "city": city_name_by_id.get(draft["shipping_city_id"] or code["shipping_city_id"], code["city_name"]),
                "postal_code": draft["postal_code"],
                "draft_id": draft["id"],
                "draft_deleted": bool(draft["deleted"]),
                "draft_saved": True,
                "published_postal_code": code["postal_code"],
            })
        else:
            merged_postal_codes.append({
                "id": code["id"],
                "shipping_city_id": code["shipping_city_id"],
                "city": code["city_name"],
                "postal_code": code["postal_code"],
                "draft_id": None,
                "draft_deleted": False,
                "draft_saved": False,
                "published_postal_code": code["postal_code"],
            })

    settings = db.execute("SELECT * FROM settings LIMIT 1").fetchone()
    settings_draft = db.execute("SELECT * FROM settings_drafts LIMIT 1").fetchone()
    return render_template("admin_shipping.html",
                           shipping_cities=merged_cities,
                           new_city_drafts=new_city_drafts,
                           postal_codes=merged_postal_codes,
                           new_postal_code_drafts=new_postal_code_drafts,
                           settings=settings,
                           settings_draft=settings_draft)

@app.route("/admin/shipping/draft/save", methods=["POST"])
@admin_required
def admin_shipping_draft_save():
    payload = request.get_json(silent=True)
    source = payload if payload is not None else request.form
    draft_type = source.get("draft_type", "city")
    db = get_db()
    if draft_type == "settings":
        fee = source.get("shipping_fee_eur", "").strip()
        try:
            fee_value = int(fee.replace(",", "").replace(" ", ""))
        except ValueError:
            return jsonify(status="error", message="Frais de livraison invalides."), 400
        db.execute(
            "INSERT INTO settings_drafts(id,shipping_fee_eur,saved_at) VALUES (1,?,CURRENT_TIMESTAMP) "
            "ON CONFLICT(id) DO UPDATE SET shipping_fee_eur=excluded.shipping_fee_eur, saved_at=CURRENT_TIMESTAMP",
            (fee_value,),
        )
        db.commit()
        return jsonify(status="ok", message="Brouillon enregistré.", draft_id=1)

    if draft_type == "postal_code":
        postal_code = source.get("postal_code", "").strip()
        shipping_postal_code_id = source.get("shipping_postal_code_id")
        shipping_city_id = source.get("shipping_city_id")
        deleted = str(source.get("deleted", "0")).lower() in ("1", "true", "yes")
        if shipping_postal_code_id:
            try:
                shipping_postal_code_id = int(shipping_postal_code_id)
            except (TypeError, ValueError):
                shipping_postal_code_id = None
        if shipping_city_id:
            try:
                shipping_city_id = int(shipping_city_id)
            except (TypeError, ValueError):
                shipping_city_id = None
        if not deleted:
            if not postal_code or not postal_code.isdigit() or len(postal_code) != 5:
                return jsonify(status="error", message="Le code postal doit contenir exactement 5 chiffres."), 400
            if not shipping_city_id:
                return jsonify(status="error", message="Ville requise pour le code postal."), 400
        draft_id = source.get("draft_id")
        if draft_id:
            try:
                draft_id = int(draft_id)
            except (TypeError, ValueError):
                draft_id = None
        if draft_id:
            existing = db.execute("SELECT * FROM shipping_postal_code_drafts WHERE id=?", (draft_id,)).fetchone()
            if existing:
                db.execute(
                    "UPDATE shipping_postal_code_drafts SET shipping_city_id=?, postal_code=?, deleted=?, saved_at=CURRENT_TIMESTAMP WHERE id=?",
                    (shipping_city_id or existing["shipping_city_id"], postal_code or existing["postal_code"], int(deleted), draft_id),
                )
                db.commit()
                return jsonify(status="ok", message="Brouillon enregistré.", draft_id=draft_id)
        if shipping_postal_code_id:
            existing = db.execute(
                "SELECT * FROM shipping_postal_code_drafts WHERE shipping_postal_code_id=? ORDER BY id DESC LIMIT 1",
                (shipping_postal_code_id,),
            ).fetchone()
            if existing:
                db.execute(
                    "UPDATE shipping_postal_code_drafts SET shipping_city_id=?, postal_code=?, deleted=?, saved_at=CURRENT_TIMESTAMP WHERE id=?",
                    (shipping_city_id or existing["shipping_city_id"], postal_code or existing["postal_code"], int(deleted), existing["id"]),
                )
                db.commit()
                return jsonify(status="ok", message="Brouillon enregistré.", draft_id=existing["id"])
        if deleted and not shipping_postal_code_id:
            return jsonify(status="ok", message="Brouillon supprimé."), 200
        cur = db.execute(
            "INSERT INTO shipping_postal_code_drafts(shipping_postal_code_id,shipping_city_id,postal_code,deleted) VALUES (?,?,?,?)",
            (shipping_postal_code_id, shipping_city_id, postal_code, int(deleted)),
        )
        db.commit()
        return jsonify(status="ok", message="Brouillon enregistré.", draft_id=cur.lastrowid)

    draft_id = source.get("draft_id")
    shipping_city_id = source.get("shipping_city_id")
    if draft_id:
        try:
            draft_id = int(draft_id)
        except (TypeError, ValueError):
            draft_id = None
    if shipping_city_id:
        try:
            shipping_city_id = int(shipping_city_id)
        except (TypeError, ValueError):
            shipping_city_id = None
    city = source.get("city", "").strip()
    fee = source.get("fee", "0").strip()
    deleted = str(source.get("deleted", "0")).lower() in ("1", "true", "yes")
    if not deleted and not city:
        return jsonify(status="error", message="Ville requise."), 400
    try:
        fee_value = int(fee.replace(",", "").replace(" ", ""))
    except ValueError:
        if deleted:
            fee_value = 0
        else:
            return jsonify(status="error", message="Frais de livraison invalides."), 400
    if draft_id:
        existing = db.execute("SELECT * FROM shipping_drafts WHERE id=?", (draft_id,)).fetchone()
        if existing:
            db.execute(
                "UPDATE shipping_drafts SET shipping_city_id=?, city=?, fee_eur=?, deleted=?, saved_at=CURRENT_TIMESTAMP WHERE id=?",
                (shipping_city_id, city or existing["city"], fee_value, int(deleted), draft_id),
            )
            db.commit()
            return jsonify(status="ok", message="Brouillon enregistré.", draft_id=draft_id)

    if shipping_city_id:
        existing = db.execute(
            "SELECT * FROM shipping_drafts WHERE shipping_city_id=? ORDER BY id DESC LIMIT 1",
            (shipping_city_id,),
        ).fetchone()
        if existing:
            db.execute(
                "UPDATE shipping_drafts SET city=?, fee_eur=?, deleted=?, saved_at=CURRENT_TIMESTAMP WHERE id=?",
                (city or existing["city"], fee_value, int(deleted), existing["id"]),
            )
            db.commit()
            return jsonify(status="ok", message="Brouillon enregistré.", draft_id=existing["id"])

    if deleted and not shipping_city_id:
        return jsonify(status="ok", message="Brouillon supprimé."), 200

    cur = db.execute(
        "INSERT INTO shipping_drafts(shipping_city_id,city,fee_eur,deleted) VALUES (?,?,?,?)",
        (shipping_city_id, city, fee_value, int(deleted)),
    )
    db.commit()
    return jsonify(status="ok", message="Brouillon enregistré.", draft_id=cur.lastrowid)

@app.route("/admin/shipping/publish", methods=["POST"])
@admin_required
def admin_shipping_publish():
    db = get_db()
    settings_draft = db.execute("SELECT * FROM settings_drafts LIMIT 1").fetchone()
    errors = []
    if settings_draft:
        try:
            db.execute("UPDATE settings SET shipping_fee_eur=? WHERE id=(SELECT id FROM settings LIMIT 1)",
                       (settings_draft["shipping_fee_eur"],))
        except sqlite3.IntegrityError:
            errors.append("Impossible de publier les frais par défaut.")

    drafts = db.execute("SELECT * FROM shipping_drafts ORDER BY id DESC").fetchall()
    latest_by_city = {}
    new_drafts = {}
    for draft in drafts:
        if draft["shipping_city_id"] is not None:
            if draft["shipping_city_id"] not in latest_by_city:
                latest_by_city[draft["shipping_city_id"]] = draft
        else:
            if draft["id"] not in new_drafts:
                new_drafts[draft["id"]] = draft

    for shipping_city_id, draft in latest_by_city.items():
        if draft["deleted"]:
            db.execute("DELETE FROM shipping_cities WHERE id=?", (shipping_city_id,))
        else:
            try:
                db.execute(
                    "UPDATE shipping_cities SET city=?, fee_eur=? WHERE id=?",
                    (draft["city"], draft["fee_eur"], shipping_city_id),
                )
            except sqlite3.IntegrityError:
                errors.append(f"Impossible de publier la ville {draft['city']}.")

    for draft in new_drafts.values():
        if draft["deleted"]:
            continue
        try:
            db.execute(
                "INSERT INTO shipping_cities(city, fee_eur) VALUES (?,?)",
                (draft["city"], draft["fee_eur"]),
            )
        except sqlite3.IntegrityError:
            errors.append(f"Impossible de publier la ville {draft['city']}.")

    postal_code_drafts = db.execute("SELECT * FROM shipping_postal_code_drafts ORDER BY id DESC").fetchall()
    latest_code_drafts = {}
    for draft in postal_code_drafts:
        if draft["shipping_postal_code_id"] is not None:
            if draft["shipping_postal_code_id"] not in latest_code_drafts:
                latest_code_drafts[draft["shipping_postal_code_id"]] = draft
        else:
            if draft["id"] not in latest_code_drafts:
                latest_code_drafts[draft["id"]] = draft

    for draft in latest_code_drafts.values():
        if draft["shipping_postal_code_id"] is not None:
            if draft["deleted"]:
                db.execute("DELETE FROM shipping_postal_codes WHERE id=?", (draft["shipping_postal_code_id"],))
                continue
            try:
                db.execute(
                    "UPDATE shipping_postal_codes SET shipping_city_id=?, postal_code=? WHERE id=?",
                    (draft["shipping_city_id"], draft["postal_code"], draft["shipping_postal_code_id"]),
                )
            except sqlite3.IntegrityError:
                errors.append(f"Impossible de publier le code postal {draft['postal_code']}.")
        else:
            if draft["deleted"]:
                continue
            try:
                db.execute(
                    "INSERT INTO shipping_postal_codes(shipping_city_id, postal_code) VALUES (?,?)",
                    (draft["shipping_city_id"], draft["postal_code"]),
                )
            except sqlite3.IntegrityError:
                errors.append(f"Impossible de publier le code postal {draft['postal_code']}." )

    db.execute("DELETE FROM shipping_drafts")
    db.execute("DELETE FROM shipping_postal_code_drafts")
    db.execute("DELETE FROM settings_drafts")
    db.commit()
    if errors:
        flash("Certaines modifications n'ont pas pu être publiées.", "error")
    else:
        flash("Modifications publiées.", "success")
    return redirect(url_for("admin_shipping"))

@app.route("/admin/shipping/draft/discard", methods=["POST"])
@admin_required
def admin_shipping_draft_discard():
    db = get_db()
    db.execute("DELETE FROM shipping_drafts")
    db.execute("DELETE FROM shipping_postal_code_drafts")
    db.execute("DELETE FROM settings_drafts")
    db.commit()
    flash("Brouillon supprimé.", "success")
    return redirect(url_for("admin_shipping"))

@app.route("/admin/shipping/city/add", methods=["POST"])
@admin_required
def admin_shipping_city_add():
    city = request.form.get("city", "").strip()
    fee = request.form.get("fee", "0").strip()
    try:
        fee_value = int(fee.replace(",", "").replace(" ", ""))
    except ValueError:
        flash("Frais de livraison invalides.", "error")
        return redirect(url_for("admin_shipping"))
    if not city:
        flash("Ville requise.", "error")
        return redirect(url_for("admin_shipping"))
    db = get_db()
    try:
        db.execute("INSERT INTO shipping_cities(city, fee_eur) VALUES (?,?)", (city, fee_value))
        db.commit()
        flash("Ville de livraison ajoutée.", "success")
    except sqlite3.IntegrityError:
        flash("Cette ville existe déjà.", "error")
    return redirect(url_for("admin_shipping"))

@app.route("/admin/shipping/city/<int:cid>/update", methods=["POST"])
@admin_required
def admin_shipping_city_update(cid):
    city = request.form.get("city", "").strip()
    fee = request.form.get("fee", "0").strip()
    try:
        fee_value = int(fee.replace(",", "").replace(" ", ""))
    except ValueError:
        flash("Frais de livraison invalides.", "error")
        return redirect(url_for("admin_shipping"))
    if not city:
        flash("Ville requise.", "error")
        return redirect(url_for("admin_shipping"))
    db = get_db()
    try:
        db.execute(
            "UPDATE shipping_cities SET city=?, fee_eur=? WHERE id=?",
            (city, fee_value, cid),
        )
        db.commit()
        flash("Ville de livraison mise à jour.", "success")
    except sqlite3.IntegrityError:
        flash("Cette ville existe déjà.", "error")
    return redirect(url_for("admin_shipping"))

@app.route("/admin/shipping/city/<int:cid>/delete", methods=["POST"])
@admin_required
def admin_shipping_city_delete(cid):
    db = get_db()
    db.execute("DELETE FROM shipping_cities WHERE id=?", (cid,))
    db.commit()
    flash("Ville de livraison supprimée.", "success")
    return redirect(url_for("admin_shipping"))

@app.route("/admin/price/<int:pid>", methods=["POST"])
@admin_required
def admin_price(pid):
    if "discard_draft" in request.form:
        db = get_db()
        db.execute("DELETE FROM product_drafts WHERE product_id=?", (pid,))
        db.commit()
        flash("Brouillon supprimé.", "success")
        return redirect(url_for("admin"))

    db = get_db()
    existing = db.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
    name = request.form.get("name", "").strip() or (existing["name"] if existing else "")
    category_id = request.form.get("category_id", "").strip()
    category_value = request.form.get("category", "").strip()
    category_name = category_value
    if category_id:
        category_row = db.execute("SELECT * FROM categories WHERE id=?", (int(category_id),)).fetchone()
        if category_row:
            category_name = category_row["name"]
    if not category_name:
        category_name = (existing["category"] if existing and existing["category"] else "Sans catégorie")

    price = request.form.get("price", "0").strip()
    old_price = request.form.get("old_price", "0").strip()
    stock = request.form.get("stock", "0").strip()
    try:
        price_value = int(price.replace(",", "").replace(" ", ""))
        old_price_value = int(old_price.replace(",", "").replace(" ", ""))
        stock_value = int(stock)
    except ValueError:
        flash("Paramètres de produit invalides.", "error")
        return redirect(url_for("admin"))
    if old_price_value < price_value:
        old_price_value = price_value

    db.execute(
        "UPDATE products SET name=?, category=?, category_id=?, price_eur=?, old_price_eur=?, stock=? WHERE id=?",
        (name, category_name, int(category_id) if category_id else None, price_value, old_price_value, stock_value, pid),
    )
    db.execute("DELETE FROM product_drafts WHERE product_id=?", (pid,))
    db.commit()
    flash("Modifications publiées.", "success")
    return redirect(url_for("admin"))

@app.route("/admin/product/<int:pid>/draft/save", methods=["POST"])
@admin_required
def admin_product_draft_save(pid):
    payload = request.get_json(silent=True)
    source = payload if payload is not None else request.form
    name = source.get("name", "").strip()
    category_id = source.get("category_id", "").strip()
    category_value = source.get("category", "").strip()
    db = get_db()
    category_name = category_value
    if category_id:
        category_row = db.execute("SELECT * FROM categories WHERE id=?", (int(category_id),)).fetchone()
        if category_row:
            category_name = category_row["name"]
    if not category_name:
        category_name = "Sans catégorie"
    price = source.get("price", "0").strip()
    old_price = source.get("old_price", "0").strip()
    stock = source.get("stock", "0").strip()
    try:
        price_value = int(price.replace(",", "").replace(" ", ""))
        old_price_value = int(old_price.replace(",", "").replace(" ", ""))
        stock_value = int(stock)
    except ValueError:
        if request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest":
            return jsonify(status="error", message="Paramètres de brouillon invalides."), 400
        flash("Paramètres de brouillon invalides.", "error")
        return redirect(url_for("admin"))
    if old_price_value < price_value:
        old_price_value = price_value
    db = get_db()
    db.execute(
        """
        INSERT INTO product_drafts(product_id,name,category,price_eur,old_price_eur,stock,saved_at)
        VALUES (?,?,?,?,?,?,CURRENT_TIMESTAMP)
        ON CONFLICT(product_id) DO UPDATE SET
            name=excluded.name,
            category=excluded.category,
            price_eur=excluded.price_eur,
            old_price_eur=excluded.old_price_eur,
            stock=excluded.stock,
            saved_at=CURRENT_TIMESTAMP
        """,
        (pid, name, category_name, price_value, old_price_value, stock_value),
    )
    db.commit()
    if request.is_json or request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return jsonify(status="ok", message="Brouillon enregistré."), 200
    flash("Brouillon enregistré.", "success")
    return redirect(url_for("admin"))

@app.route("/admin/product/<int:pid>/draft/discard", methods=["POST"])
@admin_required
def admin_product_draft_discard(pid):
    db = get_db()
    db.execute("DELETE FROM product_drafts WHERE product_id=?", (pid,))
    db.commit()
    flash("Brouillon supprimé.", "success")
    return redirect(url_for("admin"))

@app.route("/admin/product/add", methods=["GET", "POST"])
@admin_required
def admin_product_add():
    if request.method == "GET":
        db = get_db()
        return render_template("admin_add_product.html", categories=get_categories(db))
    slug = request.form.get("slug", "").strip()
    name = request.form.get("name", "").strip()
    category_id = request.form.get("category_id", "").strip()
    category_value = request.form.get("category", "").strip()
    db = get_db()
    category_name = category_value
    if category_id:
        category_row = db.execute("SELECT * FROM categories WHERE id=?", (int(category_id),)).fetchone()
        if category_row:
            category_name = category_row["name"]
    if not category_name:
        category_name = "Sans catégorie"
    price = request.form.get("price", "0").strip()
    old_price = request.form.get("old_price", "").strip()
    description = request.form.get("description", "").strip()
    stock = request.form.get("stock", "0").strip()
    upload = request.files.get("image_file")
    image = request.form.get("image", "").strip()
    if upload and upload.filename:
        saved = save_media_upload(upload, ALLOWED_IMAGE_EXTENSIONS, target_dir=UPLOADS_DIR, max_size=MAX_IMAGE_SIZE)
        if saved is None:
            flash("Format d'image non autorisé ou taille invalide.", "error")
            return redirect(url_for("admin_product_add"))
        image = saved
    if not slug or not name or not image:
        flash("Slug, nom et image sont requis.", "error")
        return redirect(url_for("admin_product_add"))
    try:
        price_value = int(price.replace(",", "").replace(" ", ""))
        old_price_value = int(old_price.replace(",", "").replace(" ", "")) if old_price else price_value
        stock_value = int(stock)
    except ValueError:
        flash("Paramètres de produit invalides.", "error")
        return redirect(url_for("admin_product_add"))
    if old_price_value < price_value:
        old_price_value = price_value
    try:
        db.execute(
            "INSERT INTO products(slug,name,category,category_id,price_eur,old_price_eur,image,description,stock) VALUES (?,?,?,?,?,?,?,?,?)",
            (slug, name, category_name, int(category_id) if category_id else None, price_value, old_price_value, image, description, stock_value),
        )
        db.commit()
        flash("Produit ajouté.", "success")
    except sqlite3.IntegrityError:
        flash("Le slug existe déjà.", "error")
    return redirect(url_for("admin"))

@app.route("/admin/product/<int:pid>/edit", methods=["GET", "POST"])
@admin_required
def admin_product_edit(pid):
    db = get_db()
    product = db.execute(
        "SELECT * FROM products WHERE id = ?",
        (pid,),
    ).fetchone()
    if not product:
        abort(404)
    if request.method == "GET":
        return render_template("admin_edit_product.html", product=product, categories=get_categories(db))

    slug = request.form.get("slug", "").strip()
    name = request.form.get("name", "").strip()
    category_id = request.form.get("category_id", "").strip()
    category_value = request.form.get("category", "").strip()
    category_name = category_value
    if category_id:
        category_row = db.execute("SELECT * FROM categories WHERE id=?", (int(category_id),)).fetchone()
        if category_row:
            category_name = category_row["name"]
    if not category_name:
        category_name = "Sans catégorie"
    price = request.form.get("price", "0").strip()
    old_price = request.form.get("old_price", "").strip()
    description = request.form.get("description", "").strip()
    stock = request.form.get("stock", "0").strip()
    upload = request.files.get("image_file")
    image = request.form.get("image", "").strip() or product["image"]
    if upload and upload.filename:
        saved = save_media_upload(upload, ALLOWED_IMAGE_EXTENSIONS, target_dir=UPLOADS_DIR, max_size=MAX_IMAGE_SIZE)
        if saved is None:
            flash("Format d'image non autorisé ou taille invalide.", "error")
            return redirect(url_for("admin_product_edit", pid=pid))
        image = saved
    if not slug or not name or not image:
        flash("Slug, nom et image sont requis.", "error")
        return redirect(url_for("admin_product_edit", pid=pid))
    try:
        price_value = int(price.replace(",", "").replace(" ", ""))
        old_price_value = int(old_price.replace(",", "").replace(" ", "")) if old_price else price_value
        stock_value = int(stock)
    except ValueError:
        flash("Paramètres de produit invalides.", "error")
        return redirect(url_for("admin_product_edit", pid=pid))
    if old_price_value < price_value:
        old_price_value = price_value
    try:
        new_category_id = int(category_id) if category_id else None
        db.execute(
            "UPDATE products SET slug=?,name=?,category=?,category_id=?,price_eur=?,old_price_eur=?,image=?,description=?,stock=? WHERE id=?",
            (
                slug,
                name,
                category_name,
                new_category_id,
                price_value,
                old_price_value,
                image,
                description,
                stock_value,
                pid,
            ),
        )

        if new_category_id is None:
            db.execute(
                "DELETE FROM homepage_section_products WHERE product_id = ? AND section_id IN (SELECT id FROM homepage_sections WHERE category_id IS NOT NULL)",
                (pid,),
            )
        else:
            db.execute(
                "DELETE FROM homepage_section_products WHERE product_id = ? AND section_id IN (SELECT id FROM homepage_sections WHERE category_id IS NULL OR category_id != ?)",
                (pid, new_category_id),
            )

        db.commit()
        flash("Produit mis à jour.", "success")
    except sqlite3.IntegrityError:
        flash("Le slug existe déjà.", "error")
    return redirect(url_for("admin"))

@app.route("/admin/product/<int:pid>/delete", methods=["POST"])
@admin_required
def admin_product_delete(pid):
    db = get_db()
    db.execute("DELETE FROM products WHERE id=?", (pid,))
    db.commit()
    flash("Produit supprimé.", "success")
    return redirect(url_for("admin"))
'''

@app.errorhandler(404)
def not_found(_): return render_template("404.html"), 404

@app.errorhandler(403)
def forbidden(_): return render_template("404.html", forbidden=True), 403

# Jinja filters for prices
@app.template_filter("eur")
def eur(value):
    amount = float(value or 0)
    v = f"{amount:,.2f}".replace(",", " ").replace(".", ",")
    return f"{v} €"

@app.template_filter("MAD")
def mad(value):
    amount = float(value or 0)
    v = f"{amount:,.2f}".replace(",", " ").replace(".", ",")
    return f"{v} MAD"


@app.template_filter('format_phone')
def format_phone(value):
    if not value:
        return ''
    try:
        return format_moroccan_phone(value)
    except Exception:
        return value

if __name__ == "__main__":
    init_db()
    try:
        with app.app_context():
            from services.admin_helpers import record_audit
            record_audit(
                actor=None,
                action='startup',
                entity_type='system',
                entity_id=None,
                details={'message': 'Application startup'},
                severity='info',
                ip_address=None,
                user_agent=None,
                request_url=None,
            )
    except Exception:
        pass
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True
    )
