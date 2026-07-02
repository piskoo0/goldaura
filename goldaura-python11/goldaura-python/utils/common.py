import csv
import io
import os
import re
import shutil
import tempfile

from flask import make_response, request, session

# phonenumbers is optional. If unavailable, we keep raw phone strings and avoid crashing.
try:
    import phonenumbers
    PHONENUMBERS_AVAILABLE = True
except ImportError:
    phonenumbers = None
    PHONENUMBERS_AVAILABLE = False


MOROCCO_PHONE_REGION = "MA"


def _strip_phone_characters(value):
    if value is None:
        return ""
    if not isinstance(value, str):
        value = str(value)
    return re.sub(r"[^0-9+]+", "", value.strip())


def _normalize_moroccan_digits(value):
    cleaned = _strip_phone_characters(value)
    if cleaned.startswith("00"):
        cleaned = "+" + cleaned[2:]
    if cleaned.startswith("+212") and cleaned[1:].isdigit():
        return cleaned
    digits = re.sub(r"\D", "", cleaned)
    if digits.startswith("0") and len(digits) == 10:
        return "+212" + digits[1:]
    if digits.startswith("212") and len(digits) == 12:
        return "+" + digits
    if len(digits) == 9:
        return "+212" + digits
    return cleaned


def normalize_moroccan_phone(value):
    if value is None:
        return ""
    raw_value = value.strip() if isinstance(value, str) else str(value).strip()
    if not raw_value:
        return ""
    normalized = _strip_phone_characters(raw_value)
    if not normalized:
        return raw_value
    if PHONENUMBERS_AVAILABLE:
        try:
            parsed = phonenumbers.parse(normalized, MOROCCO_PHONE_REGION)
            if phonenumbers.is_valid_number(parsed) and phonenumbers.region_code_for_number(parsed) == "MA":
                return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
        except Exception:
            pass
    normalized_digits = _normalize_moroccan_digits(normalized)
    if re.match(r"^\+212[0-9]{9}$", normalized_digits):
        return normalized_digits
    return raw_value


def is_valid_moroccan_phone(value):
    if not value:
        return False
    normalized = _strip_phone_characters(value)
    if not normalized:
        return False
    if PHONENUMBERS_AVAILABLE:
        try:
            parsed = phonenumbers.parse(normalized, MOROCCO_PHONE_REGION)
            return phonenumbers.is_valid_number(parsed) and phonenumbers.region_code_for_number(parsed) == "MA"
        except Exception:
            return False
    normalized_digits = _normalize_moroccan_digits(normalized)
    return bool(re.match(r"^\+212[0-9]{9}$", normalized_digits))


def format_moroccan_phone(value):
    if not value:
        return ""
    normalized = _strip_phone_characters(value)
    if not normalized:
        return ""
    if PHONENUMBERS_AVAILABLE:
        try:
            parsed = phonenumbers.parse(normalized, MOROCCO_PHONE_REGION)
            if phonenumbers.is_valid_number(parsed) and phonenumbers.region_code_for_number(parsed) == "MA":
                return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.INTERNATIONAL)
        except Exception:
            pass
    normalized_digits = _normalize_moroccan_digits(normalized)
    if re.match(r"^\+212[0-9]{9}$", normalized_digits):
        local_part = normalized_digits[4:]
        return "+212 {} {} {} {} {}".format(local_part[0], local_part[1:3], local_part[3:5], local_part[5:7], local_part[7:9])
    if re.match(r"^0[0-9]{9}$", normalized):
        return "{} {} {} {} {}".format(normalized[0:2], normalized[2:4], normalized[4:6], normalized[6:8], normalized[8:10])
    return value.strip()


def normalize_phone_value(value, default_country="MA"):
    if default_country and default_country.upper() == MOROCCO_PHONE_REGION:
        return normalize_moroccan_phone(value)
    if value is None:
        return ""
    if not isinstance(value, str):
        value = str(value)
    normalized = value.strip()
    if not normalized:
        return ""
    if not PHONENUMBERS_AVAILABLE:
        return normalized
    try:
        parsed = phonenumbers.parse(normalized, default_country)
        if phonenumbers.is_valid_number(parsed):
            return phonenumbers.format_number(parsed, phonenumbers.PhoneNumberFormat.E164)
    except Exception:
        pass
    return normalized
from werkzeug.utils import secure_filename

from config import APP_DIR
from database.db import get_db


def slugify(text: str) -> str:
    s = text.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s)
    s = re.sub(r"-+", "-", s).strip("-")
    return s or "section"


def get_cart():
    return session.setdefault("cart", {})


def normalize_postal_code(postal_code):
    if not postal_code:
        return None
    normalized = "".join(ch for ch in str(postal_code) if ch.isdigit())
    return normalized if len(normalized) == 5 else None


def coerce_bool(value, default=False):
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "on", "yes", "y"}
    try:
        return bool(int(value))
    except (TypeError, ValueError):
        return default


def coerce_int(value, default=0):
    if value is None or value == "":
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def is_valid_url(value):
    if not value or not isinstance(value, str):
        return False
    parsed = value.strip()
    return parsed.startswith(("http://", "https://")) and "/" in parsed


def build_csv_response(filename, header, rows):
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(header)
    for row in rows:
        writer.writerow(row)
    response = make_response(output.getvalue())
    response.headers["Content-Type"] = "text/csv; charset=utf-8"
    response.headers["Content-Disposition"] = f"attachment; filename={filename}"
    return response


def ensure_dir(path):
    os.makedirs(path, exist_ok=True)


def safe_upload(upload, allowed_extensions, target_dir, max_size):
    if not upload or not getattr(upload, "filename", None):
        return None
    filename = secure_filename(upload.filename)
    filename = filename.replace(" ", "-").replace("%20", "-")
    if "." not in filename or filename.rsplit(".", 1)[1].lower() not in allowed_extensions:
        return None
    upload.seek(0, os.SEEK_END)
    size = upload.tell()
    upload.seek(0)
    if size > max_size:
        return None
    ensure_dir(target_dir)
    upload_path = os.path.join(target_dir, filename)
    upload.save(upload_path)
    static_root = os.path.join(APP_DIR, "static")
    relative_path = os.path.relpath(upload_path, static_root).replace("\\", "/")
    return relative_path


def get_request_param(key, default="", cast=str):
    value = request.args.get(key, default)
    return cast(value) if value is not None else default


def flash_message(message, category="success"):
    from flask import flash
    flash(message, category)


def parse_form_values(form, keys):
    return {key: form.get(key, "") for key in keys}


def copy_or_create_category(db, category_name):
    if not category_name:
        return None
    category_name = category_name.strip()
    if not category_name:
        return None
    row = db.execute("SELECT id FROM categories WHERE name=? COLLATE NOCASE", (category_name,)).fetchone()
    if row:
        return row[0]
    db.execute("INSERT INTO categories(name) VALUES (?)", (category_name,))
    return db.execute("SELECT id FROM categories WHERE name=? COLLATE NOCASE", (category_name,)).fetchone()[0]


def import_products_csv(upload):
    if not upload or not upload.filename:
        raise ValueError("Aucun fichier CSV de produits fourni.")
    try:
        stream = io.StringIO(upload.stream.read().decode("utf-8-sig"))
    except Exception as exc:
        raise ValueError(f"Impossible de lire le fichier CSV : {exc}") from exc
    reader = csv.DictReader(stream)
    if not reader.fieldnames:
        raise ValueError("Le fichier CSV doit contenir des en-têtes.")
    expected = {"slug", "name", "category", "price_eur"}
    if not expected.issubset({h.strip() for h in reader.fieldnames}):
        raise ValueError("Le CSV doit contenir les colonnes : slug, name, category, price_eur.")
    created = 0
    updated = 0
    errors = []
    db = get_db()
    try:
        for index, row in enumerate(reader, start=2):
            slug = row.get("slug", "").strip()
            name = row.get("name", "").strip()
            category = row.get("category", "").strip()
            price_raw = row.get("price_eur", "").strip()
            if not slug or not name or not price_raw:
                errors.append(f"Ligne {index} : slug, name et price_eur sont requis.")
                continue
            try:
                price_eur = int(price_raw)
            except ValueError:
                errors.append(f"Ligne {index} : price_eur invalide.")
                continue
            old_price_raw = row.get("old_price_eur", "").strip()
            old_price_eur = price_eur
            if old_price_raw:
                try:
                    old_price_eur = int(old_price_raw)
                except ValueError:
                    errors.append(f"Ligne {index} : old_price_eur invalide.")
                    continue
            stock_raw = row.get("stock", "").strip()
            stock = int(stock_raw) if stock_raw.isdigit() else 0
            image = row.get("image", "").strip() or ""
            description = row.get("description", "").strip() or ""
            category_id = copy_or_create_category(db, category) if category else None
            existing = db.execute("SELECT id FROM products WHERE slug=?", (slug,)).fetchone()
            if existing:
                db.execute(
                    "UPDATE products SET name=?, category=?, category_id=?, price_eur=?, old_price_eur=?, stock=?, image=?, description=? WHERE slug=?",
                    (name, category, category_id, price_eur, old_price_eur, stock, image, description, slug),
                )
                updated += 1
            else:
                db.execute(
                    "INSERT INTO products(slug, name, category, category_id, price_eur, old_price_eur, stock, image, description) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (slug, name, category, category_id, price_eur, old_price_eur, stock, image, description),
                )
                created += 1
        db.commit()
    except Exception as exc:
        db.rollback()
        raise ValueError(f"Erreur lors de l'import CSV : {exc}") from exc
    return created, updated, errors
