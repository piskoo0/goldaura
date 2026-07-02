import json
import os
from typing import Any
from urllib.parse import urlencode

from flask import current_app, render_template, url_for
from werkzeug.routing import BuildError

from config import ALLOWED_IMAGE_EXTENSIONS, ALLOWED_VIDEO_EXTENSIONS, MAX_MEDIA_SIZE, MEDIA_UPLOADS_DIR
from database.db import get_db
from services.upload_service import save_media_upload

PAGE_VERSION_DRAFT = "draft"
PAGE_VERSION_PUBLISHED = "published"

PAGE_TITLE_OVERRIDES = {
    "main.index": "Home",
    "shop.boutique": "Shop",
    "shop.product_detail": "Product Page",
    "main.about": "About Us",
    "main.contact": "Contact",
    "shop.cart": "Cart",
    "shop.checkout": "Checkout",
    "auth.login": "Login",
    "auth.register": "Register",
    "auth.forgot_password": "Forgot Password",
    "main.account": "Account",
    "main.profile": "Profile",
    "main.favorites": "Wishlist",
    "main.account_orders": "Orders",
    "main.track_order": "Track Order",
}

PAGE_GROUP_OVERRIDES = {
    "main.index": "Storefront",
    "shop.boutique": "Storefront",
    "shop.product_detail": "Storefront",
    "main.about": "Brand",
    "main.contact": "Brand",
    "shop.cart": "Checkout",
    "shop.checkout": "Checkout",
    "auth.login": "Account",
    "auth.register": "Account",
    "auth.forgot_password": "Account",
    "main.account": "Account",
    "main.profile": "Account",
    "main.favorites": "Account",
    "main.account_orders": "Account",
    "main.track_order": "Account",
}

EXCLUDED_ENDPOINTS = {
    "static",
    "main.newsletter_subscribe",
    "main.profile_update",
    "main.profile_avatar",
    "main.profile_password",
    "main.profile_preferences",
    "main.download_invoice_token",
    "main.fav_toggle",
    "shop.api_products",
    "shop.cart_add",
    "shop.cart_update",
    "shop.cart_remove",
    "auth.logout",
}

PROTECTED_ENDPOINTS = {
    "main.account",
    "main.profile",
    "main.favorites",
    "main.account_orders",
    "main.account_order_detail",
    "main.account_order_tracking",
    "main.account_order_invoice",
}

DEFAULT_PAGE_DATA = {
    "elements": [],
    "sections": [],
}

STYLE_KEYS = {
    "color",
    "backgroundColor",
    "fontFamily",
    "fontSize",
    "fontWeight",
    "letterSpacing",
    "lineHeight",
    "textAlign",
    "padding",
    "paddingTop",
    "paddingRight",
    "paddingBottom",
    "paddingLeft",
    "margin",
    "marginTop",
    "marginRight",
    "marginBottom",
    "marginLeft",
    "width",
    "height",
    "maxWidth",
    "minHeight",
    "borderRadius",
    "borderColor",
    "borderWidth",
    "borderStyle",
    "boxShadow",
    "backgroundImage",
    "backgroundSize",
    "backgroundPosition",
    "backgroundRepeat",
    "opacity",
    "gap",
    "justifyContent",
    "alignItems",
    "display",
    "gridTemplateColumns",
    "objectFit",
}

CONTENT_KEYS = {"text", "href", "src", "alt", "placeholder"}
SECTION_KEYS = {
    "id",
    "type",
    "eyebrow",
    "title",
    "body",
    "button_text",
    "button_url",
    "image_url",
    "background_color",
    "text_color",
    "accent_color",
    "layout",
    "items",
}


def empty_page_data():
    return {
        "elements": [],
        "sections": [],
    }


def _json_loads(raw_value: Any, fallback: Any):
    if raw_value in (None, ""):
        if isinstance(fallback, dict):
            return dict(fallback)
        if isinstance(fallback, list):
            return list(fallback)
        return fallback
    try:
        return json.loads(raw_value)
    except (TypeError, json.JSONDecodeError):
        if isinstance(fallback, dict):
            return dict(fallback)
        if isinstance(fallback, list):
            return list(fallback)
        return fallback


def _serialize_json(value: Any):
    return json.dumps(value, ensure_ascii=True, separators=(",", ":"))


def _titleize_endpoint(endpoint: str):
    if endpoint in PAGE_TITLE_OVERRIDES:
        return PAGE_TITLE_OVERRIDES[endpoint]
    short_name = endpoint.split(".")[-1].replace("_", " ").strip()
    if not short_name:
        return "Page"
    return " ".join(word.capitalize() for word in short_name.split())


def _page_group(endpoint: str):
    return PAGE_GROUP_OVERRIDES.get(endpoint, "Storefront")


def _is_public_page(rule):
    if "GET" not in rule.methods:
        return False
    endpoint = rule.endpoint or ""
    if endpoint in EXCLUDED_ENDPOINTS:
        return False
    if endpoint.startswith("admin.") or endpoint.startswith("admin_"):
        return False
    if rule.rule.startswith("/admin") or rule.rule.startswith("/static") or rule.rule.startswith("/api"):
        return False
    if endpoint.endswith("_toggle") or endpoint.endswith("_update") or endpoint.endswith("_remove") or endpoint.endswith("_add"):
        return False
    if endpoint.endswith("_invoice_pdf"):
        return False
    return True


def _get_first_value(sql, column_name, db=None, fallback=None):
    db = db or get_db()
    row = db.execute(sql).fetchone()
    if not row:
        return fallback
    try:
        return row[column_name]
    except (TypeError, KeyError, IndexError):
        return fallback


def _get_sample_view_args(rule, db=None):
    db = db or get_db()
    args = {}
    for arg_name in sorted(rule.arguments):
        if arg_name == "slug":
            args[arg_name] = _get_first_value("SELECT slug FROM products ORDER BY id ASC LIMIT 1", "slug", db=db, fallback="seed-aurora-tote")
            continue
        if arg_name == "oid":
            args[arg_name] = _get_first_value("SELECT id FROM orders ORDER BY id ASC LIMIT 1", "id", db=db, fallback=1)
            continue
        if arg_name == "pid":
            args[arg_name] = _get_first_value("SELECT id FROM products ORDER BY id ASC LIMIT 1", "id", db=db, fallback=1)
            continue
        if arg_name == "token":
            return None
        args[arg_name] = 1
    return args


def _append_preview_params(url_value):
    separator = "&" if "?" in url_value else "?"
    params = urlencode({"builder_preview": "1", "builder_state": PAGE_VERSION_DRAFT})
    return f"{url_value}{separator}{params}"


def _build_preview_url(endpoint, rule, db=None):
    db = db or get_db()
    view_args = _get_sample_view_args(rule, db=db)
    if view_args is None:
        return ""
    try:
        return _append_preview_params(url_for(endpoint, **view_args))
    except BuildError:
        return ""


def discover_public_pages(flask_app=None, db=None):
    flask_app = flask_app or current_app
    db = db or get_db()
    pages = []
    for rule in sorted(flask_app.url_map.iter_rules(), key=lambda item: item.rule):
        if not _is_public_page(rule):
            continue
        endpoint = rule.endpoint
        pages.append(
            {
                "page_key": endpoint,
                "endpoint": endpoint,
                "title": _titleize_endpoint(endpoint),
                "group_name": _page_group(endpoint),
                "rule": rule.rule,
                "preview_url": _build_preview_url(endpoint, rule, db=db),
                "is_dynamic": 1 if bool(rule.arguments) else 0,
                "is_protected": 1 if endpoint in PROTECTED_ENDPOINTS else 0,
            }
        )
    return pages


def sync_page_registry(flask_app=None, db=None):
    flask_app = flask_app or current_app
    db = db or get_db()
    pages = discover_public_pages(flask_app=flask_app, db=db)
    for page in pages:
        db.execute(
            """
            INSERT INTO cms_pages(page_key, endpoint, rule, title, group_name, preview_url, is_dynamic, is_protected, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(page_key) DO UPDATE SET
                endpoint=excluded.endpoint,
                rule=excluded.rule,
                title=excluded.title,
                group_name=excluded.group_name,
                preview_url=excluded.preview_url,
                is_dynamic=excluded.is_dynamic,
                is_protected=excluded.is_protected,
                updated_at=CURRENT_TIMESTAMP
            """,
            (
                page["page_key"],
                page["endpoint"],
                page["rule"],
                page["title"],
                page["group_name"],
                page["preview_url"],
                page["is_dynamic"],
                page["is_protected"],
            ),
        )
    db.commit()
    rows = db.execute("SELECT * FROM cms_pages ORDER BY group_name ASC, title ASC").fetchall()
    return [dict(row) for row in rows]


def _normalize_styles(raw_styles):
    styles = {}
    if not isinstance(raw_styles, dict):
        return styles
    for mode_name, mode_styles in raw_styles.items():
        if mode_name not in {"desktop", "tablet", "mobile"}:
            continue
        if not isinstance(mode_styles, dict):
            continue
        sanitized = {}
        for style_key, style_value in mode_styles.items():
            if style_key not in STYLE_KEYS:
                continue
            sanitized[style_key] = str(style_value or "").strip()
        styles[mode_name] = sanitized
    return styles


def _normalize_content(raw_content):
    content = {}
    if not isinstance(raw_content, dict):
        return content
    for key, value in raw_content.items():
        if key not in CONTENT_KEYS:
            continue
        content[key] = str(value or "")
    return content


def _normalize_element(element):
    if not isinstance(element, dict):
        return None
    selector = str(element.get("selector") or "").strip()
    if not selector:
        return None
    normalized = {
        "selector": selector,
        "type": str(element.get("type") or "text"),
        "label": str(element.get("label") or ""),
        "content": _normalize_content(element.get("content") or {}),
        "styles": _normalize_styles(element.get("styles") or {}),
    }
    return normalized


def _normalize_sections(raw_sections):
    sections = []
    if not isinstance(raw_sections, list):
        return sections
    for raw_section in raw_sections:
        if not isinstance(raw_section, dict):
            continue
        section = {key: raw_section.get(key) for key in SECTION_KEYS if key in raw_section}
        section.setdefault("id", str(raw_section.get("id") or os.urandom(6).hex()))
        section.setdefault("type", "rich_text")
        section.setdefault("layout", "centered")
        section.setdefault("items", [])
        if not isinstance(section["items"], list):
            section["items"] = []
        section["items"] = [str(item) for item in section["items"] if str(item or "").strip()]
        for key in ("eyebrow", "title", "body", "button_text", "button_url", "image_url", "background_color", "text_color", "accent_color", "layout"):
            section[key] = str(section.get(key) or "")
        sections.append(section)
    return sections


def normalize_page_data(payload):
    if not isinstance(payload, dict):
        return empty_page_data()
    elements = []
    seen_selectors = set()
    for raw_element in payload.get("elements", []):
        normalized = _normalize_element(raw_element)
        if not normalized:
            continue
        if normalized["selector"] in seen_selectors:
            continue
        seen_selectors.add(normalized["selector"])
        elements.append(normalized)
    return {
        "elements": elements,
        "sections": _normalize_sections(payload.get("sections", [])),
    }


def next_page_version_number(page_key, db=None):
    db = db or get_db()
    row = db.execute(
        "SELECT COALESCE(MAX(version_number), 0) AS max_version FROM cms_page_versions WHERE page_key = ?",
        (page_key,),
    ).fetchone()
    return int(row["max_version"] or 0) + 1


def get_page_builder_page(page_key, flask_app=None, db=None):
    db = db or get_db()
    flask_app = flask_app or current_app
    sync_page_registry(flask_app=flask_app, db=db)
    row = db.execute("SELECT * FROM cms_pages WHERE page_key = ?", (page_key,)).fetchone()
    return dict(row) if row else None


def _serialize_version(row):
    if not row:
        return None
    return {
        "id": row["id"],
        "page_key": row["page_key"],
        "version_number": row["version_number"],
        "status": row["status"],
        "title": row["title"] or "",
        "data": normalize_page_data(_json_loads(row["data"], DEFAULT_PAGE_DATA)),
        "seo_title": row["seo_title"] or "",
        "meta_description": row["meta_description"] or "",
        "meta_keywords": row["meta_keywords"] or "",
        "og_image": row["og_image"] or "",
        "canonical_url": row["canonical_url"] or "",
        "notes": row["notes"] or "",
        "created_by": row["created_by"],
        "created_at": row["created_at"] or "",
        "published_at": row["published_at"] or "",
    }


def get_page_versions(page_key, status=None, limit=20, db=None):
    db = db or get_db()
    sql = "SELECT * FROM cms_page_versions WHERE page_key = ?"
    args = [page_key]
    if status:
        sql += " AND status = ?"
        args.append(status)
    sql += " ORDER BY id DESC LIMIT ?"
    args.append(int(limit))
    rows = db.execute(sql, tuple(args)).fetchall()
    return [_serialize_version(row) for row in rows]


def get_latest_page_version(page_key, status, db=None):
    versions = get_page_versions(page_key, status=status, limit=1, db=db)
    return versions[0] if versions else None


def get_page_editor_state(page_key, flask_app=None, db=None):
    db = db or get_db()
    page = get_page_builder_page(page_key, flask_app=flask_app, db=db)
    published_version = get_latest_page_version(page_key, PAGE_VERSION_PUBLISHED, db=db)
    draft_version = get_latest_page_version(page_key, PAGE_VERSION_DRAFT, db=db)
    active_version = draft_version or published_version
    active_data = active_version["data"] if active_version else empty_page_data()
    seo = {
        "seo_title": active_version["seo_title"] if active_version else "",
        "meta_description": active_version["meta_description"] if active_version else "",
        "meta_keywords": active_version["meta_keywords"] if active_version else "",
        "og_image": active_version["og_image"] if active_version else "",
        "canonical_url": active_version["canonical_url"] if active_version else "",
    }
    return {
        "page": page,
        "published_version": published_version,
        "draft_version": draft_version,
        "active_version": active_version,
        "data": active_data,
        "seo": seo,
        "history": get_page_versions(page_key, limit=15, db=db),
    }


def save_page_draft(page_key, payload, seo=None, actor_id=None, actor_name=None, note="Draft saved", flask_app=None, db=None):
    db = db or get_db()
    flask_app = flask_app or current_app
    page = get_page_builder_page(page_key, flask_app=flask_app, db=db)
    if not page:
        raise ValueError("Unknown page key")
    data = normalize_page_data(payload)
    seo = seo or {}
    version_number = next_page_version_number(page_key, db=db)
    db.execute(
        """
        INSERT INTO cms_page_versions(page_key, version_number, status, title, data, seo_title, meta_description, meta_keywords, og_image, canonical_url, notes, created_by)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            page_key,
            version_number,
            PAGE_VERSION_DRAFT,
            page["title"],
            _serialize_json(data),
            str(seo.get("seo_title") or ""),
            str(seo.get("meta_description") or ""),
            str(seo.get("meta_keywords") or ""),
            str(seo.get("og_image") or ""),
            str(seo.get("canonical_url") or ""),
            note,
            actor_id,
        ),
    )
    db.commit()
    return get_latest_page_version(page_key, PAGE_VERSION_DRAFT, db=db)


def publish_page(page_key, payload=None, seo=None, actor_id=None, actor_name=None, note="Published", flask_app=None, db=None):
    db = db or get_db()
    flask_app = flask_app or current_app
    page = get_page_builder_page(page_key, flask_app=flask_app, db=db)
    if not page:
        raise ValueError("Unknown page key")
    if payload is None or seo is None:
        latest_draft = get_latest_page_version(page_key, PAGE_VERSION_DRAFT, db=db)
        if latest_draft:
            payload = latest_draft["data"]
            seo = {
                "seo_title": latest_draft["seo_title"],
                "meta_description": latest_draft["meta_description"],
                "meta_keywords": latest_draft["meta_keywords"],
                "og_image": latest_draft["og_image"],
                "canonical_url": latest_draft["canonical_url"],
            }
        else:
            payload = payload or empty_page_data()
            seo = seo or {}
    data = normalize_page_data(payload)
    version_number = next_page_version_number(page_key, db=db)
    db.execute(
        """
        INSERT INTO cms_page_versions(page_key, version_number, status, title, data, seo_title, meta_description, meta_keywords, og_image, canonical_url, notes, created_by, published_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        """,
        (
            page_key,
            version_number,
            PAGE_VERSION_PUBLISHED,
            page["title"],
            _serialize_json(data),
            str((seo or {}).get("seo_title") or ""),
            str((seo or {}).get("meta_description") or ""),
            str((seo or {}).get("meta_keywords") or ""),
            str((seo or {}).get("og_image") or ""),
            str((seo or {}).get("canonical_url") or ""),
            note,
            actor_id,
        ),
    )
    db.commit()
    return get_latest_page_version(page_key, PAGE_VERSION_PUBLISHED, db=db)


def get_page_runtime_context(endpoint, use_draft=False, flask_app=None, db=None):
    if not endpoint:
        return None
    db = db or get_db()
    flask_app = flask_app or current_app
    if endpoint in EXCLUDED_ENDPOINTS or endpoint.startswith("admin."):
        return None
    page = get_page_builder_page(endpoint, flask_app=flask_app, db=db)
    if not page:
        return None
    version_status = PAGE_VERSION_DRAFT if use_draft else PAGE_VERSION_PUBLISHED
    version = get_latest_page_version(endpoint, version_status, db=db)
    if not version and use_draft:
        version = get_latest_page_version(endpoint, PAGE_VERSION_PUBLISHED, db=db)
    data = version["data"] if version else empty_page_data()
    return {
        "page_key": page["page_key"],
        "endpoint": page["endpoint"],
        "title": page["title"],
        "group_name": page["group_name"],
        "rule": page["rule"],
        "preview_url": page["preview_url"],
        "is_dynamic": bool(page["is_dynamic"]),
        "is_protected": bool(page["is_protected"]),
        "seo_title": version["seo_title"] if version else "",
        "meta_description": version["meta_description"] if version else "",
        "meta_keywords": version["meta_keywords"] if version else "",
        "og_image": version["og_image"] if version else "",
        "canonical_url": version["canonical_url"] if version else "",
        "data": data,
        "version_status": version["status"] if version else "",
        "version_id": version["id"] if version else None,
        "history_count": len(get_page_versions(endpoint, limit=5, db=db)),
    }


def render_page_sections_html(sections):
    normalized_sections = _normalize_sections(sections)
    if not normalized_sections:
        return ""
    return render_template("_cms_sections.html", cms_sections=normalized_sections)


def list_media_assets():
    assets = []
    static_root = current_app.static_folder or ""
    search_roots = [
        os.path.join(static_root, "uploads", "media"),
        os.path.join(static_root, "uploads", "products"),
        os.path.join(static_root, "img"),
    ]
    for root_path in search_roots:
        if not os.path.isdir(root_path):
            continue
        for entry in sorted(os.listdir(root_path), reverse=True):
            full_path = os.path.join(root_path, entry)
            if not os.path.isfile(full_path):
                continue
            extension = entry.rsplit(".", 1)[-1].lower() if "." in entry else ""
            if extension in ALLOWED_IMAGE_EXTENSIONS:
                kind = "image"
            elif extension in ALLOWED_VIDEO_EXTENSIONS:
                kind = "video"
            else:
                continue
            rel_path = os.path.relpath(full_path, static_root).replace("\\", "/")
            assets.append(
                {
                    "name": entry,
                    "kind": kind,
                    "url": url_for("static", filename=rel_path),
                    "path": rel_path,
                }
            )
    return assets


def upload_media_asset(upload):
    allowed_extensions = set(ALLOWED_IMAGE_EXTENSIONS) | set(ALLOWED_VIDEO_EXTENSIONS)
    saved_path = save_media_upload(
        upload,
        allowed_extensions,
        target_dir=MEDIA_UPLOADS_DIR,
        max_size=MAX_MEDIA_SIZE,
        filename_hint="cms-asset",
    )
    if not saved_path:
        return None
    extension = saved_path.rsplit(".", 1)[-1].lower() if "." in saved_path else ""
    kind = "image" if extension in ALLOWED_IMAGE_EXTENSIONS else "video"
    return {
        "name": os.path.basename(saved_path),
        "kind": kind,
        "url": url_for("static", filename=saved_path),
        "path": saved_path,
    }

