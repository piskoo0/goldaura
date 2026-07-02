import hashlib
import hmac
import os
import re
import shutil
import tempfile
import json
from datetime import datetime, timedelta
from functools import wraps
from urllib.parse import urlparse

from flask import flash, g, redirect, request, send_file, session, url_for
from itsdangerous import URLSafeTimedSerializer
from werkzeug.utils import secure_filename

from config import APP_DIR, SECRET_KEY
from database.db import DB_PATH, get_db
from services.email_service import get_smtp_settings, send_smtp_message
from services.home_service import get_about_page, get_home_hero
from services.product_service import (
    get_categories,
    get_homepage_section,
    get_homepage_section_product_ids,
    get_homepage_sections,
    get_section_product_ids,
)
from utils.common import (
    build_csv_response,
    coerce_bool,
    coerce_int,
    copy_or_create_category,
    get_cart,
    import_products_csv,
    normalize_postal_code,
    safe_upload,
    slugify,
)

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
    return get_db().execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()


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
    if normalized in {"ceo", "éco"}:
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


def record_audit(actor=None, action=None, entity_type=None, entity_id=None, old_value=None, new_value=None, details=None, role=None, severity='info', ip_address=None, user_agent=None, request_url=None):
    db = get_db()
    try:
        cursor = db.execute(
            "INSERT INTO audit_logs(user_id, username, role, action, entity_type, entity_id, old_value, new_value, details, ip_address, user_agent, request_url, severity) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                actor["id"] if actor and hasattr(actor, 'get') else (actor['id'] if actor else None),
                actor["username"] if actor and hasattr(actor, 'get') else (actor['username'] if actor else None),
                role or (actor.get('role') if actor and hasattr(actor, 'get') else (actor['role'] if actor else None)),
                action,
                entity_type,
                str(entity_id) if entity_id is not None else None,
                old_value if isinstance(old_value, str) else (json.dumps(old_value) if old_value is not None else None),
                new_value if isinstance(new_value, str) else (json.dumps(new_value) if new_value is not None else None),
                details if isinstance(details, str) else (json.dumps(details) if details is not None else None),
                ip_address,
                user_agent,
                request_url,
                severity,
            ),
        )
        db.commit()
        new_id = cursor.lastrowid
        return True
    except Exception as exc:
        db.rollback()
        try:
            import logging
            logging.exception('Failed to write audit log: %s', exc)
        except Exception:
            pass
        return False


def send_monitoring_notification(alert_type, subject, body, html=None, severity='critical'):
    settings = None
    try:
        settings = get_settings() or {}
    except Exception:
        settings = {}

    if not settings:
        return False

    if alert_type == 'system_error' and not settings.get('notification_system_errors'):
        return False
    if alert_type == 'security_alert' and not settings.get('notification_security_alerts'):
        return False
    if alert_type == 'login_failure' and not settings.get('notification_login_failure'):
        return False

    admin_email = settings.get('smtp_shop_email')
    if not admin_email:
        return False

    cfg = get_smtp_settings(get_settings)
    if not cfg.get('host') or not cfg.get('user') or not cfg.get('password'):
        return False

    success, error = send_smtp_message(cfg, admin_email, subject, body, html=html)
    try:
        if success:
            record_audit(
                actor=None,
                action=f'alert_sent:{alert_type}',
                entity_type='monitoring',
                new_value={'subject': subject},
                severity=severity,
                ip_address=None,
                user_agent=None,
                request_url=None,
            )
    except Exception:
        pass

    return success


def log_audit(*args, **kwargs):
    """
    Backwards-compatible wrapper for legacy calls.
    Old signature used in places: log_audit(actor, target_user, old_role, new_role, action, ip_address)
    New preferred usage: record_audit(actor=..., action=..., entity_type=..., entity_id=..., old_value=..., new_value=..., severity='info', ...)
    """
    try:
        # detect old-style call pattern
        if len(args) >= 6:
            actor = args[0]
            target_user = args[1]
            old_role = args[2]
            new_role = args[3]
            action = args[4]
            ip_address = args[5]
            # map to new schema
            record_audit(actor=actor, action=action, entity_type='user', entity_id=(target_user.get('id') if target_user else None), old_value={'role': old_role}, new_value={'role': new_role}, role=(actor.get('role') if actor and hasattr(actor,'get') else None), ip_address=ip_address)
            return
    except Exception:
        pass
    # fallback: assume caller passed named args for record_audit
    return record_audit(*args, **kwargs)


def role_required(*allowed_roles):
    def decorator(f):
        @wraps(f)
        def wrap(*args, **kwargs):
            user = current_user()
            if not user:
                flash("Veuillez vous connecter.", "info")
                return redirect(url_for("login", next=request.path))
            if get_user_role(user) not in set(allowed_roles):
                from flask import abort

                abort(403)
            return f(*args, **kwargs)

        return wrap

    return decorator


def super_ceo_required(f):
    @wraps(f)
    def wrap(*args, **kwargs):
        user = current_user()
        if not user:
            flash("Veuillez vous connecter.", "info")
            return redirect(url_for("login", next=request.path))
        if not is_super_ceo(user):
            from flask import abort

            abort(403)
        return f(*args, **kwargs)

    return wrap


def login_required(f):
    @wraps(f)
    def wrap(*args, **kwargs):
        if not session.get("user_id"):
            flash("Veuillez vous connecter.", "info")
            return redirect(url_for("login", next=request.path))
        return f(*args, **kwargs)

    return wrap


def admin_required(f):
    @wraps(f)
    def wrap(*args, **kwargs):
        user = current_user()
        if not user or not is_admin_user(user):
            from flask import abort

            abort(403)
        return f(*args, **kwargs)

    return wrap


def ceo_required(f):
    @wraps(f)
    def wrap(*args, **kwargs):
        user = current_user()
        if not user:
            flash("Veuillez vous connecter.", "info")
            return redirect(url_for("login", next=request.path))
        if not is_admin_user(user):
            from flask import abort

            abort(403)
        if not is_ceo(user):
            flash("You do not have permission to access this page.", "error")
            return redirect(url_for("admin_dashboard"))
        return f(*args, **kwargs)

    return wrap


def get_serializer():
    return URLSafeTimedSerializer(SECRET_KEY, salt="password-reset-salt")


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


YOUTUBE_REGEXES = [
    re.compile(r"(?:https?:\\/\\/)?(?:www\\.)?youtube\\.com\\/watch\\?v=([a-zA-Z0-9_-]{6,})"),
    re.compile(r"(?:https?:\\/\\/)?(?:www\\.)?youtube\\.com\\/embed\\/([a-zA-Z0-9_-]{6,})"),
    re.compile(r"(?:https?:\\/\\/)?youtu\\.be\\/([a-zA-Z0-9_-]{6,})"),
]


def extract_youtube_id(url):
    if not url:
        return None
    for rx in YOUTUBE_REGEXES:
        match = rx.search(url)
        if match:
            return match.group(1)
    try:
        parsed = urlparse(url)
        query = parsed.query
        for part in query.split("&"):
            if part.startswith("v="):
                return part.split("=", 1)[1]
    except Exception:
        pass
    return None


def get_media_type(url):
    if not url:
        return "image"
    lowered = url.lower()
    if "youtube.com" in lowered or "youtu.be" in lowered:
        return "youtube"
    for ext in ["mp4", "mov", "webm", "mkv", "avi"]:
        if lowered.endswith("." + ext):
            return "video"
    for ext in ["jpg", "jpeg", "png", "gif", "webp", "svg"]:
        if lowered.endswith("." + ext):
            return "image"
    if any(part in lowered for part in ("/videos/", "/video/", "cdn.video", "media/")):
        return "video"
    return "image"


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
        "shop_whatsapp": "+212 6 08 35 61 88",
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


def build_series(db, period, value_column="total_eur"):
    now = datetime.now()
    if period == "today":
        buckets = []
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        for index in range(6):
            bucket_start = start + timedelta(hours=index * 4)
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
        for index in range(7):
            day = now.date() - timedelta(days=6 - index)
            labels.append(day.strftime("%d %b"))
        rows = db.execute(
            "SELECT strftime('%Y-%m-%d', created_at) AS day, COALESCE(SUM(total_eur),0) AS total FROM orders WHERE created_at >= ? GROUP BY day ORDER BY day",
            ((now - timedelta(days=6)).strftime("%Y-%m-%d 00:00:00"),),
        ).fetchall()
        lookup = {row["day"]: int(row["total"] or 0) for row in rows}
        return [{"label": label, "value": lookup.get((now.date() - timedelta(days=6 - index)).strftime("%Y-%m-%d"), 0)} for index, label in enumerate(labels)]
    if period == "30d":
        labels = []
        for index in range(30):
            day = now.date() - timedelta(days=29 - index)
            labels.append(day.strftime("%d"))
        rows = db.execute(
            "SELECT strftime('%Y-%m-%d', created_at) AS day, COALESCE(SUM(total_eur),0) AS total FROM orders WHERE created_at >= ? GROUP BY day ORDER BY day",
            ((now - timedelta(days=29)).strftime("%Y-%m-%d 00:00:00"),),
        ).fetchall()
        lookup = {row["day"]: int(row["total"] or 0) for row in rows}
        return [{"label": label, "value": lookup.get((now.date() - timedelta(days=29 - index)).strftime("%Y-%m-%d"), 0)} for index, label in enumerate(labels)]
    labels = []
    for index in range(12):
        month = (now.month - index - 1) % 12 + 1
        year = now.year - (1 if now.month - index <= 1 else 0)
        labels.append(datetime(year, month, 1).strftime("%b %Y"))
    rows = db.execute(
        "SELECT strftime('%Y-%m', created_at) AS month, COALESCE(SUM(total_eur),0) AS total FROM orders GROUP BY month ORDER BY month"
    ).fetchall()
    lookup = {row["month"]: int(row["total"] or 0) for row in rows}
    data = []
    for index in range(12):
        month = (now.month - index - 1) % 12 + 1
        year = now.year - (1 if now.month - index <= 1 else 0)
        key = f"{year:04d}-{month:02d}"
        data.append({"label": datetime(year, month, 1).strftime("%b %Y"), "value": lookup.get(key, 0)})
    return list(reversed(data))


def _coerce_bool(value, default=False):
    return coerce_bool(value, default)


def _coerce_int(value, default=0):
    return coerce_int(value, default)


def _is_valid_url(value):
    if not value or not isinstance(value, str):
        return False
    parsed = urlparse(value.strip())
    return parsed.scheme in {"http", "https"} and bool(parsed.netloc)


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


def _export_products_csv():
    db = get_db()
    rows = db.execute("SELECT slug, name, category, price_eur, old_price_eur, stock, image, description FROM products ORDER BY id").fetchall()
    header = ["slug", "name", "category", "price_eur", "old_price_eur", "stock", "image", "description"]
    return build_csv_response("products-export.csv", header, [
        [row["slug"], row["name"], row["category"], row["price_eur"], row["old_price_eur"], row["stock"], row["image"], row["description"]]
        for row in rows
    ])


def _export_customers_csv():
    db = get_db()
    rows = db.execute("SELECT email, username, full_name, phone, role, is_admin, is_active, created_at FROM users ORDER BY id").fetchall()
    header = ["email", "username", "full_name", "phone", "role", "is_admin", "is_active", "created_at"]
    return build_csv_response("customers-export.csv", header, [
        [row["email"], row["username"], row["full_name"], row["phone"], row["role"], row["is_admin"], row["is_active"], row["created_at"]]
        for row in rows
    ])


def _export_orders_csv():
    db = get_db()
    rows = db.execute("SELECT id, user_id, full_name, phone, email, address, city, zip, country, total_eur, shipping_fee_eur, payment_method, payment_status, status, created_at FROM orders ORDER BY id").fetchall()
    header = ["id", "user_id", "full_name", "phone", "email", "address", "city", "zip", "country", "total_eur", "shipping_fee_eur", "payment_method", "payment_status", "status", "created_at"]
    return build_csv_response("orders-export.csv", header, [
        [row["id"], row["user_id"], row["full_name"], row["phone"], row["email"], row["address"], row["city"], row["zip"], row["country"], row["total_eur"], row["shipping_fee_eur"], row["payment_method"], row["payment_status"], row["status"], row["created_at"]]
        for row in rows
    ])
