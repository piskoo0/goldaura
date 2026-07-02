import sqlite3
import os
from flask import render_template, request, redirect, url_for, session, flash, abort, jsonify, current_app as app, send_file
from . import admin_bp
from services.email_service import get_smtp_settings
from services.invoice_service import generate_invoice_pdf_bytes, get_missing_invoice_dependencies
from services.shop_service import update_order_status
from services.upload_service import save_media_upload, allowed_file, allowed_image_file, ensure_dir, ensure_uploads_dir
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from services.product_service import get_section_product_ids
from services.website_builder_service import (
    get_builder_component_library,
    sync_builder_foundation,
)
from services.page_builder_service import (
    get_page_editor_state,
    list_media_assets,
    publish_page,
    save_page_draft,
    sync_page_registry,
    upload_media_asset,
)
from services.admin_helpers import (
    admin_required as _admin_required,
    ceo_required as _ceo_required,
    get_db,
    get_categories,
    get_homepage_section_product_ids,
    get_homepage_section,
    get_about_page,
    get_home_hero,
    extract_youtube_id,
    get_media_type,
    slugify,
    current_user,
    is_admin_user,
    get_settings,
    build_series,
    normalize_payment_status_value,
    STATUS_OPTIONS,
    PAYMENT_STATUS_OPTIONS,
    PAYMENT_METHOD_OPTIONS,
    ROLE_CUSTOMER,
    ROLE_ADMINISTRATOR,
    ROLE_CEO,
    ROLE_SUPER_CEO,
    ROLE_HIERARCHY,
    normalize_role_value,
    is_permanent_ceo,
    can_assign_role,
    can_change_user_role,
    can_manage_user,
    is_super_ceo,
    log_audit,
    record_audit,
    send_smtp_message,
    _coerce_int,
    _coerce_bool,
    _is_valid_url,
    _download_database_backup,
    _restore_database_backup,
    _export_products_csv,
    _export_customers_csv,
    _export_orders_csv,
)
from config import (
    UPLOADS_DIR,
    MEDIA_UPLOADS_DIR,
    ALLOWED_IMAGE_EXTENSIONS,
    ALLOWED_VIDEO_EXTENSIONS,
    MAX_IMAGE_SIZE,
    MAX_MEDIA_SIZE,
    APP_DIR,
)
from datetime import datetime
import json
from utils.common import build_csv_response, format_moroccan_phone, is_valid_moroccan_phone, normalize_phone_value

admin_required = _admin_required
ceo_required = _ceo_required


def refresh_invoice_pdf_dependency_state():
    missing_pdf_dependencies = get_missing_invoice_dependencies()
    app.config['MISSING_PDF_DEPENDENCIES'] = missing_pdf_dependencies
    print(
        "Invoice PDF dependency check:",
        f"MISSING_PDF_DEPENDENCIES={missing_pdf_dependencies}",
        f"reportlab_available={'reportlab' not in missing_pdf_dependencies}",
        f"Pillow_available={'Pillow' not in missing_pdf_dependencies}",
    )
    return missing_pdf_dependencies


@admin_bp.route("/admin")
@admin_required
def admin():
    return admin_products()


@admin_bp.route("/admin/products")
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


@admin_bp.route("/admin/dashboard")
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


@admin_bp.route("/admin/homepage")
@admin_required
def admin_homepage():
    db = get_db()
    sync_builder_foundation(db)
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


_WEBSITE_BUILDER_PAGE_PRESETS = [
    {
        "slug": "home",
        "title": "Homepage",
        "icon": "bi-house-door",
        "preferred_keys": ["main.index", "index"],
    },
    {
        "slug": "boutique",
        "title": "Boutique",
        "icon": "bi-bag",
        "preferred_keys": ["shop.boutique", "boutique"],
    },
    {
        "slug": "about",
        "title": "About",
        "icon": "bi-gem",
        "preferred_keys": ["main.about", "about"],
    },
    {
        "slug": "contact",
        "title": "Contact",
        "icon": "bi-chat-dots",
        "preferred_keys": ["main.contact", "contact"],
    },
]


def _website_builder_page_preset_for_key(page_key):
    for preset in _WEBSITE_BUILDER_PAGE_PRESETS:
        if page_key in preset["preferred_keys"]:
            return preset
    return None


def _website_builder_pages_with_status(db=None):
    db = db or get_db()
    sync_page_registry(flask_app=app, db=db)
    rows = db.execute("SELECT * FROM cms_pages ORDER BY title COLLATE NOCASE").fetchall()
    rows_by_key = {row["page_key"]: dict(row) for row in rows}
    pages = []
    for preset in _WEBSITE_BUILDER_PAGE_PRESETS:
        page_row = None
        for candidate_key in preset["preferred_keys"]:
            if candidate_key in rows_by_key:
                page_row = dict(rows_by_key[candidate_key])
                break
        if not page_row:
            continue
        state = get_page_editor_state(page_row["page_key"], flask_app=app, db=db)
        draft_version = state.get("draft_version") or {}
        published_version = state.get("published_version") or {}
        pages.append(
            {
                "page_key": page_row["page_key"],
                "slug": preset["slug"],
                "title": preset["title"],
                "icon": preset["icon"],
                "endpoint": page_row["endpoint"],
                "rule": page_row["rule"],
                "group_name": page_row["group_name"],
                "preview_url": page_row["preview_url"],
                "is_dynamic": bool(page_row["is_dynamic"]),
                "is_protected": bool(page_row["is_protected"]),
                "has_draft": bool(draft_version.get("id")),
                "latest_draft_version": draft_version.get("version_number"),
                "latest_published_version": published_version.get("version_number"),
                "status": "draft" if draft_version.get("id") else ("published" if published_version.get("id") else "live"),
            }
        )
    return pages


def _website_builder_editor_state(page_key, db=None):
    if not page_key:
        return {}
    db = db or get_db()
    state = get_page_editor_state(page_key, flask_app=app, db=db)
    page = state.get("page")
    if not page:
        return {}
    preset = _website_builder_page_preset_for_key(page.get("page_key"))
    decorated_page = dict(page)
    if preset:
        decorated_page["slug"] = preset["slug"]
        decorated_page["display_title"] = preset["title"]
        decorated_page["icon"] = preset["icon"]
    else:
        decorated_page["slug"] = page.get("page_key", "")
        decorated_page["display_title"] = page.get("title", "Page")
        decorated_page["icon"] = "bi-layout-text-window"
    state["page"] = decorated_page
    return state


@admin_bp.route("/admin/website-builder")
@admin_required
def admin_website_builder():
    db = get_db()
    builder_pages = _website_builder_pages_with_status(db=db)
    requested_page = request.args.get("page", "").strip()
    page_keys = {page["page_key"] for page in builder_pages}
    active_builder_page_key = requested_page if requested_page in page_keys else (builder_pages[0]["page_key"] if builder_pages else "")
    builder_state = _website_builder_editor_state(active_builder_page_key, db=db) if active_builder_page_key else {}
    return render_template(
        "admin_website_builder.html",
        builder_pages=builder_pages,
        builder_components=get_builder_component_library(db=db),
        builder_media_assets=list_media_assets(),
        builder_state=builder_state,
        active_builder_page_key=active_builder_page_key,
    )


@admin_bp.route("/admin/website-builder/api/pages")
@admin_required
def admin_website_builder_pages_api():
    db = get_db()
    return jsonify({"pages": _website_builder_pages_with_status(db=db)})


@admin_bp.route("/admin/website-builder/api/pages/<page_key>")
@admin_required
def admin_website_builder_page_api(page_key):
    db = get_db()
    state = _website_builder_editor_state(page_key, db=db)
    if not state:
        return jsonify({"error": "Page not found"}), 404
    return jsonify(state)


@admin_bp.route("/admin/website-builder/api/pages/<page_key>/draft", methods=["POST"])
@admin_required
def admin_website_builder_page_draft_api(page_key):
    db = get_db()
    payload = request.get_json(silent=True) or {}
    actor = current_user()
    try:
        save_page_draft(
            page_key,
            payload.get("data") or {},
            seo=payload.get("seo") or {},
            actor_id=actor["id"] if actor else None,
            actor_name=(actor["username"] or actor["full_name"]) if actor else "",
            note=str(payload.get("note") or "Saved from Website Builder"),
            flask_app=app,
            db=db,
        )
    except ValueError:
        return jsonify({"error": "Page not found"}), 404
    return jsonify(
        {
            "message": "Draft saved.",
            "state": _website_builder_editor_state(page_key, db=db),
            "pages": _website_builder_pages_with_status(db=db),
        }
    )


@admin_bp.route("/admin/website-builder/api/pages/<page_key>/publish", methods=["POST"])
@admin_required
def admin_website_builder_page_publish_api(page_key):
    db = get_db()
    payload = request.get_json(silent=True) or {}
    actor = current_user()
    try:
        publish_page(
            page_key,
            payload=payload.get("data"),
            seo=payload.get("seo"),
            actor_id=actor["id"] if actor else None,
            actor_name=(actor["username"] or actor["full_name"]) if actor else "",
            note=str(payload.get("note") or "Published from Website Builder"),
            flask_app=app,
            db=db,
        )
    except ValueError:
        return jsonify({"error": "Page not found"}), 404
    return jsonify(
        {
            "message": "Page published.",
            "state": _website_builder_editor_state(page_key, db=db),
            "pages": _website_builder_pages_with_status(db=db),
        }
    )


@admin_bp.route("/admin/website-builder/api/components")
@admin_required
def admin_website_builder_components_api():
    db = get_db()
    return jsonify({"components": get_builder_component_library(db=db)})


@admin_bp.route("/admin/website-builder/api/media", methods=["GET", "POST"])
@admin_required
def admin_website_builder_media_api():
    if request.method == "GET":
        return jsonify({"assets": list_media_assets()})

    upload = request.files.get("file")
    if not upload or not getattr(upload, "filename", ""):
        return jsonify({"error": "No file uploaded"}), 400
    asset = upload_media_asset(upload)
    if not asset:
        return jsonify({"error": "Unsupported file or invalid upload"}), 400
    return jsonify({"asset": asset, "assets": list_media_assets()}), 201


def _redirect_with_admin_tab(endpoint):
    active_tab = (request.args.get("tab") or request.form.get("tab") or "").strip()
    if active_tab:
        return redirect(url_for(endpoint, tab=active_tab))
    return redirect(url_for(endpoint))


@admin_bp.route("/admin/about", methods=["GET", "POST"])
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
            saved = save_media_upload(upload_image, ALLOWED_IMAGE_EXTENSIONS)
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
                    saved = save_media_upload(image_upload, ALLOWED_IMAGE_EXTENSIONS)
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


@admin_bp.route("/admin/home/hero", methods=["GET", "POST"])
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
            saved = save_media_upload(upload_video, ALLOWED_VIDEO_EXTENSIONS, target_dir=os.path.join(UPLOADS_DIR, "uploads"))
            if saved is None:
                flash("Le fichier vidéo n'est pas valide ou dépasse la taille autorisée.", "danger")
                return _redirect_with_admin_tab("admin_home_hero")
            media_url = f"/static/{saved}"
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


def _get_section_products_by_category(db, category_id, exclude_ids=None, q=None):
    query = 'SELECT p.*, COALESCE(c.name, p.category) AS category_name FROM products p LEFT JOIN categories c ON p.category_id = c.id WHERE p.category_id = ?'
    params = [category_id]
    if q:
        query += ' AND LOWER(p.name) LIKE ?'
        params.append(f'%{q.lower()}%')
    if exclude_ids:
        query += f' AND p.id NOT IN ({",".join("?" for _ in exclude_ids)})'
        params.extend(exclude_ids)
    query += ' ORDER BY p.name COLLATE NOCASE'
    return db.execute(query, params).fetchall()


def _cleanup_section_products_by_category(db, section_id, category_id):
    if category_id is None:
        return
    db.execute(
        'DELETE FROM homepage_section_products WHERE section_id = ? AND product_id IN (SELECT id FROM products WHERE category_id IS NULL OR category_id != ?)',
        (section_id, category_id),
    )


def _get_section_products_by_section(db, section_id):
    return db.execute(
        'SELECT p.*, COALESCE(c.name, p.category) AS category_name '
        'FROM homepage_section_products hsp '
        'JOIN products p ON p.id = hsp.product_id '
        'LEFT JOIN categories c ON p.category_id = c.id '
        'WHERE hsp.section_id = ? '
        'ORDER BY hsp.position ASC',
        (section_id,),
    ).fetchall()


@admin_bp.route('/admin/homepage/section/products', methods=['GET'])
@admin_required
def admin_homepage_section_products():
    db = get_db()
    category_id = request.args.get('category_id', '').strip()
    if not category_id or not category_id.isdigit():
        return jsonify({'products': []})

    q = request.args.get('q', '').strip()
    exclude_ids_param = request.args.get('exclude_ids', '').strip()
    exclude_ids = [int(pid) for pid in exclude_ids_param.split(',') if pid.isdigit()]

    products = _get_section_products_by_category(
        db,
        int(category_id),
        exclude_ids=exclude_ids or None,
        q=q,
    )

    return jsonify({
        'products': [
            {
                'id': product['id'],
                'name': product['name'],
                'category_id': product['category_id'],
                'category_name': product['category_name'],
                'price': f"{product['price_eur']} DH",
                'image': product['image'] or '',
            }
            for product in products
        ]
    })

@admin_bp.route('/admin/homepage/section/new', methods=['GET', 'POST'])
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
        unique_product_ids = []
        for pid in product_ids:
            if pid not in unique_product_ids:
                unique_product_ids.append(pid)
        if not unique_product_ids:
            flash('Sélectionnez au moins un produit pour la section.', 'danger')
            categories = get_categories(db)
            available_products = _get_section_products_by_category(db, int(category_id)) if category_id and category_id.isdigit() else []
            return render_template('admin_homepage_section_form.html', section=None, selected_products=[], available_products=available_products, selected_product_ids=unique_product_ids, categories=categories, current_category_id=int(category_id) if category_id and category_id.isdigit() else None)

        placeholders = ','.join('?' for _ in unique_product_ids)
        valid_count = db.execute(
            f'SELECT COUNT(*) AS c FROM products WHERE id IN ({placeholders}) AND category_id = ?',
            (*unique_product_ids, int(category_id)),
        ).fetchone()['c']
        if valid_count != len(unique_product_ids):
            flash('Tous les produits doivent appartenir à la catégorie sélectionnée.', 'danger')
            categories = get_categories(db)
            available_products = _get_section_products_by_category(db, int(category_id)) if category_id and category_id.isdigit() else []
            return render_template('admin_homepage_section_form.html', section=None, selected_products=[], available_products=available_products, selected_product_ids=unique_product_ids, categories=categories, current_category_id=int(category_id) if category_id and category_id.isdigit() else None)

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
        product_ids = [int(pid) for pid in request.form.getlist('product_ids[]') if pid.isdigit()]
        unique_product_ids = []
        for pid in product_ids:
            if pid not in unique_product_ids:
                unique_product_ids.append(pid)
        for position, product_id in enumerate(unique_product_ids):
            db.execute(
                'INSERT OR IGNORE INTO homepage_section_products(section_id, product_id, position) VALUES (?,?,?)',
                (section_id, product_id, position),
            )
        db.commit()
        try:
            new = db.execute('SELECT * FROM homepage_sections WHERE id=?', (section_id,)).fetchone()
            record_audit(actor=current_user(), action='create_homepage_section', entity_type='homepage_section', entity_id=section_id, new_value=dict(new) if new else None, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
        except Exception:
            pass
        flash('Section ajoutée avec succès.', 'success')
        return redirect(url_for('admin_homepage'))

    categories = get_categories(db)
    return render_template('admin_homepage_section_form.html', section=None, selected_products=[], available_products=[], selected_product_ids=[], categories=categories, current_category_id=None)


@admin_bp.route('/admin/homepage/section/<int:section_id>/edit', methods=['GET', 'POST'])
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

        category_id_int = int(category_id)
        _cleanup_section_products_by_category(db, section_id, category_id_int)

        product_ids = [int(pid) for pid in request.form.getlist('product_ids[]') if pid.isdigit()]
        new_ids = []
        for pid in product_ids:
            if pid not in new_ids:
                new_ids.append(pid)

        valid_ids = []
        if new_ids:
            placeholders = ','.join('?' for _ in new_ids)
            valid_rows = db.execute(
                f'SELECT id FROM products WHERE id IN ({placeholders}) AND category_id = ?',
                (*new_ids, category_id_int),
            ).fetchall()
            valid_set = {row['id'] for row in valid_rows}
            valid_ids = [pid for pid in new_ids if pid in valid_set]

        # Update section meta
        db.execute(
            'UPDATE homepage_sections SET title = ?, subtitle = ?, category_id = ?, sort_order = ?, max_products = ? WHERE id = ?',
            (title, subtitle, category_id_int, sort_order, max_products, section_id),
        )
        # Preserve existing product relations unless explicitly removed by the admin.
        # Compute existing assignments and synchronize positions/inserts/deletes accordingly.
        existing_rows = db.execute('SELECT product_id FROM homepage_section_products WHERE section_id = ? ORDER BY position ASC', (section_id,)).fetchall()
        existing_ids = [r['product_id'] for r in existing_rows]

        # Insert any new relations (preserve order from valid_ids)
        for position, pid in enumerate(valid_ids):
            if pid not in existing_ids:
                db.execute('INSERT OR IGNORE INTO homepage_section_products(section_id, product_id, position) VALUES (?,?,?)', (section_id, pid, position))
            else:
                # update position for existing
                db.execute('UPDATE homepage_section_products SET position=? WHERE section_id=? AND product_id=?', (position, section_id, pid))

        # Remove relations that admin explicitly removed (present before, not present now)
        ids_to_remove = [eid for eid in existing_ids if eid not in valid_ids]
        for rid in ids_to_remove:
            db.execute('DELETE FROM homepage_section_products WHERE section_id=? AND product_id=?', (section_id, rid))
        db.commit()
        try:
            new = get_homepage_section(section_id, db)
            record_audit(actor=current_user(), action='edit_homepage_section', entity_type='homepage_section', entity_id=section_id, old_value=section, new_value=new, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
        except Exception:
            pass
        flash('Section mise à jour.', 'success')
        return redirect(url_for('admin_homepage'))

    category_id = section['category_id'] if section and section['category_id'] is not None else None
    if category_id:
        _cleanup_section_products_by_category(db, section_id, category_id)
        db.commit()
        _cleanup_section_products_by_category(db, section_id, category_id)
        db.commit()
        selected_product_ids = get_section_product_ids(section_id, db)
        selected_products = _get_section_products_by_section(db, section_id)
        available_products = _get_section_products_by_category(db, category_id, exclude_ids=selected_product_ids if selected_product_ids else None)
    else:
        selected_product_ids = []
        selected_products = []
        available_products = []
    categories = get_categories(db)
    return render_template(
        'admin_homepage_section_form.html',
        section=section,
        selected_products=selected_products,
        available_products=available_products,
        selected_product_ids=selected_product_ids,
        categories=categories,
        current_category_id=category_id,
    )


@admin_bp.route('/admin/homepage/section/<int:section_id>/delete', methods=['POST'])
@admin_required
def admin_homepage_section_delete(section_id):
    db = get_db()
    old = db.execute('SELECT * FROM homepage_sections WHERE id = ?', (section_id,)).fetchone()
    db.execute('DELETE FROM homepage_sections WHERE id = ?', (section_id,))
    db.commit()
    try:
        record_audit(actor=current_user(), action='delete_homepage_section', entity_type='homepage_section', entity_id=section_id, old_value=dict(old) if old else None, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
    except Exception:
        pass
    flash('Section supprimée.', 'success')
    return redirect(url_for('admin_homepage'))


@admin_bp.route('/admin/homepage/action', methods=['POST'])
@admin_required
def admin_homepage_action():
    db = get_db()
    data = request.get_json() or {}
    action = data.get('action')
    try:
        if action == 'add_product':
            section_id = int(data.get('section_id'))
            product_id = int(data.get('product_id'))
            cur = db.execute('SELECT MAX(position) AS m FROM homepage_section_products WHERE section_id=?', (section_id,)).fetchone()
            next_pos = (cur[0] if cur is not None and cur[0] is not None else 0) + 1
            db.execute('INSERT OR IGNORE INTO homepage_section_products(section_id, product_id, position) VALUES (?,?,?)', (section_id, product_id, next_pos))
            db.commit()
            try:
                record_audit(actor=current_user(), action='add_product_to_section', entity_type='homepage_section', entity_id=section_id, new_value={'product_id': product_id, 'position': next_pos}, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
            except Exception:
                pass
            return jsonify({'ok': True})

        if action == 'remove_product':
            section_id = int(data.get('section_id'))
            product_id = int(data.get('product_id'))
            db.execute('DELETE FROM homepage_section_products WHERE section_id=? AND product_id=?', (section_id, product_id))
            db.commit()
            try:
                record_audit(actor=current_user(), action='remove_product_from_section', entity_type='homepage_section', entity_id=section_id, old_value={'product_id': product_id}, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
            except Exception:
                pass
            return jsonify({'ok': True})

        if action == 'reorder':
            section_id = int(data.get('section_id'))
            product_ids = data.get('product_ids') or []
            for pos, pid in enumerate(product_ids):
                db.execute('UPDATE homepage_section_products SET position=? WHERE section_id=? AND product_id=?', (pos, section_id, int(pid)))
            db.commit()
            try:
                record_audit(actor=current_user(), action='reorder_section_products', entity_type='homepage_section', entity_id=section_id, new_value={'order': product_ids}, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
            except Exception:
                pass
            return jsonify({'ok': True})

        if action == 'create_section':
            title = data.get('title', '').strip()[:200]
            subtitle = data.get('subtitle', '').strip()[:400]
            sort_order = int(data.get('sort_order') or 0)
            max_products = int(data.get('max_products') or 0)
            slug = slugify(title)
            base = slug
            i = 1
            while db.execute('SELECT id FROM homepage_sections WHERE slug=?', (slug,)).fetchone():
                slug = f"{base}-{i}"
                i += 1
            db.execute('INSERT INTO homepage_sections(slug,title,subtitle,sort_order,max_products) VALUES (?,?,?,?,?)', (slug, title, subtitle, sort_order, max_products))
            db.commit()
            try:
                new = db.execute('SELECT * FROM homepage_sections WHERE slug=?', (slug,)).fetchone()
                record_audit(actor=current_user(), action='create_homepage_section', entity_type='homepage_section', entity_id=new['id'] if new else None, new_value=dict(new) if new else None, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
            except Exception:
                pass
            return jsonify({'ok': True})

        if action == 'edit_section':
            section_id = int(data.get('section_id'))
            title = data.get('title', '').strip()[:200]
            subtitle = data.get('subtitle', '').strip()[:400]
            sort_order = int(data.get('sort_order') or 0)
            max_products = int(data.get('max_products') or 0)
            old = db.execute('SELECT * FROM homepage_sections WHERE id=?', (section_id,)).fetchone()
            db.execute('UPDATE homepage_sections SET title=?, subtitle=?, sort_order=?, max_products=? WHERE id=?', (title, subtitle, sort_order, max_products, section_id))
            db.commit()
            try:
                new = db.execute('SELECT * FROM homepage_sections WHERE id=?', (section_id,)).fetchone()
                record_audit(actor=current_user(), action='edit_homepage_section', entity_type='homepage_section', entity_id=section_id, old_value=dict(old) if old else None, new_value=dict(new) if new else None, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
            except Exception:
                pass
            return jsonify({'ok': True})

        if action == 'delete_section':
            section_id = int(data.get('section_id'))
            old = db.execute('SELECT * FROM homepage_sections WHERE id=?', (section_id,)).fetchone()
            db.execute('DELETE FROM homepage_sections WHERE id=?', (section_id,))
            db.commit()
            try:
                record_audit(actor=current_user(), action='delete_homepage_section', entity_type='homepage_section', entity_id=section_id, old_value=dict(old) if old else None, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
            except Exception:
                pass
            return jsonify({'ok': True})

    except Exception as e:
        db.rollback()
        return jsonify({'ok': False, 'error': str(e)}), 400

    return jsonify({'ok': False, 'error': 'unknown action'}), 400


@admin_bp.route("/admin/statistics")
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


@admin_bp.route("/admin/audit-logs")
@admin_required
def admin_audit_logs():
    return render_template('admin_audit_logs.html')


def _build_audit_log_query(request_args, limit=100):
    sql = "SELECT * FROM audit_logs WHERE 1=1"
    args = []
    q = request_args.get('q','').strip()
    user_filter = request_args.get('user','').strip()
    role = request_args.get('role','').strip()
    action = request_args.get('action','').strip()
    entity = request_args.get('entity','').strip()
    severity = request_args.get('severity','').strip()
    date_from = request_args.get('from','')
    date_to = request_args.get('to','')
    last_id = request_args.get('last_id', type=int)

    if q:
        sql += " AND (username LIKE ? OR action LIKE ? OR entity_type LIKE ? OR ip_address LIKE ? OR user_agent LIKE ? )"
        like = f"%{q}%"
        args.extend([like, like, like, like, like])
    if user_filter:
        sql += " AND username LIKE ?"
        args.append(f"%{user_filter}%")
    if role:
        sql += " AND role = ?"
        args.append(role)
    if action:
        sql += " AND action LIKE ?"
        args.append(f"%{action}%")
    if entity:
        sql += " AND entity_type LIKE ?"
        args.append(f"%{entity}%")
    if severity:
        sql += " AND severity = ?"
        args.append(severity)
    if date_from:
        sql += " AND date(created_at) >= date(?)"
        args.append(date_from)
    if date_to:
        sql += " AND date(created_at) <= date(?)"
        args.append(date_to)
    if last_id is not None:
        sql += " AND id > ?"
        args.append(last_id)
    ip_address = request_args.get('ip','').strip()
    if ip_address:
        sql += " AND ip_address LIKE ?"
        args.append(f"%{ip_address}%")

    sql += f" ORDER BY created_at DESC LIMIT {limit}"
    return sql, args


@admin_bp.route('/admin/audit-logs/live')
@admin_required
def admin_audit_logs_live():
    db = get_db()
    sql, args = _build_audit_log_query(request.args)
    rows = db.execute(sql, args).fetchall()
    logs = [dict(r) for r in rows]
    stats = {
        'today': db.execute("SELECT COUNT(*) AS c FROM audit_logs WHERE date(created_at)=date('now')").fetchone()['c'],
        'week': db.execute("SELECT COUNT(*) AS c FROM audit_logs WHERE created_at >= datetime('now','-7 days')").fetchone()['c'],
        'month': db.execute("SELECT COUNT(*) AS c FROM audit_logs WHERE created_at >= datetime('now','-30 days')").fetchone()['c'],
        'total': db.execute("SELECT COUNT(*) AS c FROM audit_logs").fetchone()['c'],
        'critical': db.execute("SELECT COUNT(*) AS c FROM audit_logs WHERE severity='critical'").fetchone()['c'],
        'failed_logins': db.execute("SELECT COUNT(*) AS c FROM audit_logs WHERE action LIKE '%failed_login%' OR action LIKE '%Failed login%'").fetchone()['c'],
    }
    return jsonify({'logs': logs, 'stats': stats})


@admin_bp.route('/admin/audit-logs/export')
@admin_required
def admin_audit_logs_export():
    user = current_user()
    if not is_super_ceo(user):
        from flask import abort
        abort(403)
    fmt = request.args.get('format','csv')
    db = get_db()
    sql, args = _build_audit_log_query(request.args, limit=5000)
    rows = db.execute(sql, args).fetchall()
    header = ['id','created_at','username','role','action','entity_type','entity_id','ip_address','user_agent','request_url','severity','old_value','new_value','details']
    out = []
    for r in rows:
        out.append([
            r['id'],
            r['created_at'],
            r['username'],
            r['role'],
            r['action'],
            r['entity_type'],
            r['entity_id'],
            r['ip_address'],
            r['user_agent'],
            r['request_url'],
            r['severity'],
            r['old_value'],
            r['new_value'],
            r.get('details') if isinstance(r, dict) else r['details'],
        ])
    if fmt == 'csv':
        return build_csv_response('audit_logs.csv', header, out)
    return build_csv_response('audit_logs.csv', header, out)


@admin_bp.route('/admin/audit-logs/<int:lid>')
@admin_required
def admin_audit_log_detail(lid):
    db = get_db()
    row = db.execute('SELECT * FROM audit_logs WHERE id=?', (lid,)).fetchone()
    if not row:
        abort(404)
    # Return JSON for modal
    res = dict(row)
    return jsonify(res)


@admin_bp.route('/admin/audit-logs/<int:lid>/delete', methods=['POST'])
@admin_required
def admin_audit_log_delete(lid):
    user = current_user()
    if not is_super_ceo(user):
        from flask import abort
        abort(403)
    db = get_db()
    db.execute('DELETE FROM audit_logs WHERE id=?', (lid,))
    db.commit()
    flash('Audit log deleted.', 'success')
    return redirect(url_for('admin_audit_logs'))


@admin_bp.route("/admin/users", methods=["GET", "POST"])
@ceo_required
def admin_users():
    db = get_db()
    q = request.args.get("q", "").strip()
    filter_type = request.args.get("filter", "all")
    view_user_id = request.args.get("view", type=int)
    edit_user_id = request.args.get("edit", type=int)
    edit_admin_id = request.args.get("edit_admin", type=int)
    edit_client_id = request.args.get("edit_client", type=int)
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
                if phone and not is_valid_moroccan_phone(phone):
                    flash("Numéro de téléphone marocain invalide.", "error")
                else:
                    try:
                        phone_e164 = normalize_phone_value(phone) if phone else ''
                        db.execute(
                            "INSERT INTO users(email,username,password_hash,full_name,phone,role,is_admin,is_active) VALUES (?,?,?,?,?,?,?,1)",
                            (
                                email,
                                username,
                                generate_password_hash(password),
                                full_name,
                                phone_e164,
                                role,
                                1 if role in {ROLE_ADMINISTRATOR, ROLE_CEO, ROLE_SUPER_CEO} else 0,
                            ),
                        )
                        db.commit()
                        try:
                            new = db.execute('SELECT * FROM users WHERE email=?', (email,)).fetchone()
                            record_audit(actor=current_user(), action='create_user', entity_type='user', entity_id=new['id'] if new else None, new_value={'email': email, 'username': username, 'role': role}, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
                        except Exception:
                            pass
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
                        if phone and not is_valid_moroccan_phone(phone):
                            flash("Numéro de téléphone marocain invalide.", "error")
                        else:
                            try:
                                phone_e164 = normalize_phone_value(phone) if phone else ''

                                if password:
                                    db.execute(
                                        "UPDATE users SET email=?, username=?, full_name=?, phone=?, password_hash=?, role=?, is_admin=? WHERE id=?",
                                        (
                                            email,
                                            username,
                                            full_name,
                                            phone_e164,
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
                                            phone_e164,
                                            new_role,
                                            1 if new_role in {ROLE_ADMINISTRATOR, ROLE_CEO, ROLE_SUPER_CEO} else 0,
                                            uid,
                                        ),
                                    )
                                if user["role"] != new_role:
                                    log_audit(current, user, user["role"], new_role, "Role updated", request.remote_addr)
                                db.commit()
                                try:
                                    new = db.execute('SELECT * FROM users WHERE id=?', (uid,)).fetchone()
                                    record_audit(actor=current_user(), action='edit_user', entity_type='user', entity_id=uid, old_value=dict(user) if user else None, new_value=dict(new) if new else None, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
                                except Exception:
                                    pass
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
                elif is_permanent_ceo(user):
                    flash("Le compte permanent du CEO (goldaura) ne peut pas être modifié.", "error")
                elif is_super_ceo(user) and not is_super_ceo(current):
                    flash("Le rôle du Super CEO ne peut être modifié.", "error")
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
            elif is_permanent_ceo(user):
                flash("Le compte permanent du CEO (goldaura) ne peut pas être désactivé.", "error")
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
            elif is_permanent_ceo(user):
                flash("Le compte permanent du CEO (goldaura) ne peut pas être supprimé.", "error")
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
    edit_admin_user = None
    edit_client_user = None
    if view_user_id:
        view_user = db.execute("SELECT * FROM users WHERE id=?", (view_user_id,)).fetchone()
    if edit_user_id:
        edit_user = db.execute("SELECT * FROM users WHERE id=?", (edit_user_id,)).fetchone()
    if edit_admin_id:
        edit_admin_user = db.execute("SELECT * FROM users WHERE id=? AND role!=?", (edit_admin_id, ROLE_CUSTOMER)).fetchone()
    if edit_client_id:
        edit_client_user = db.execute("SELECT * FROM users WHERE id=? AND role=?", (edit_client_id, ROLE_CUSTOMER)).fetchone()

    return render_template(
        "admin_users.html",
        users=users,
        administrators=administrators,
        customers=customers,
        q=q,
        filter_type=filter_type,
        view_user=view_user,
        edit_user=edit_user,
        edit_admin_user=edit_admin_user,
        edit_client_user=edit_client_user,
        administrator_count=len(administrators),
        customer_count=len(customers),
        active_user_count=active_user_count,
        current_user=current_user(),
        can_assign_ceo_role=can_assign_ceo_role,
    )


@admin_bp.route("/admin/users/administrator/add", methods=["POST"])
@ceo_required
def admin_users_administrator_add():
    db = get_db()
    current = current_user()
    email = request.form.get("email", "").strip().lower()
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    full_name = request.form.get("full_name", "").strip()
    phone = request.form.get("phone", "").strip()
    requested_role = request.form.get("role", ROLE_ADMINISTRATOR)
    role = normalize_role_value(requested_role)
    if role not in ROLE_HIERARCHY:
        role = ROLE_ADMINISTRATOR
    if role in {ROLE_CEO, ROLE_SUPER_CEO} and not is_permanent_ceo(current):
        flash("Seul l'utilisateur goldaura peut attribuer le rôle CEO.", "error")
        return redirect(url_for("admin_users", q=request.form.get("q", "").strip(), filter=request.form.get("filter", "all")))
    if not can_assign_role(current, role):
        flash("Vous n'avez pas l'autorisation d'assigner ce rôle.", "error")
        return redirect(url_for("admin_users", q=request.form.get("q", "").strip(), filter=request.form.get("filter", "all")))
    if not email or not username or not password:
        flash("Email, nom d'utilisateur et mot de passe sont requis.", "error")
        return redirect(url_for("admin_users", q=request.form.get("q", "").strip(), filter=request.form.get("filter", "all")))
    try:
        if phone and not is_valid_moroccan_phone(phone):
            flash("Numéro de téléphone marocain invalide.", "error")
        else:
            phone_e164 = normalize_phone_value(phone) if phone else ''

            db.execute(
                "INSERT INTO users(email,username,password_hash,full_name,phone,role,is_admin,is_active) VALUES (?,?,?,?,?,?,?,1)",
                (
                    email,
                    username,
                    generate_password_hash(password),
                    full_name,
                    phone_e164,
                    role,
                    1 if role in {ROLE_ADMINISTRATOR, ROLE_CEO, ROLE_SUPER_CEO} else 0,
                ),
            )
            db.commit()
            try:
                new = db.execute('SELECT * FROM users WHERE email=?', (email,)).fetchone()
                record_audit(actor=current_user(), action='create_user', entity_type='user', entity_id=new['id'] if new else None, new_value={'email': email, 'username': username, 'role': role}, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
            except Exception:
                pass
            flash("Utilisateur ajouté.", "success")
    except sqlite3.IntegrityError:
        flash("Email ou nom d'utilisateur déjà utilisé.", "error")
    return redirect(url_for("admin_users", q=request.form.get("q", "").strip(), filter=request.form.get("filter", "all")))


@admin_bp.route("/admin/users/administrator/<int:uid>/edit", methods=["POST"])
@ceo_required
def admin_users_administrator_edit(uid):
    db = get_db()
    current = current_user()
    user = db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not user:
        flash("Utilisateur introuvable.", "error")
        return redirect(url_for("admin_users", q=request.form.get("q", "").strip(), filter=request.form.get("filter", "all")))
    if is_permanent_ceo(user) and not is_permanent_ceo(current):
        flash("Le compte permanent du CEO (goldaura) ne peut pas être modifié par d'autres administrateurs.", "error")
        return redirect(url_for("admin_users", q=request.form.get("q", "").strip(), filter=request.form.get("filter", "all")))
    if is_super_ceo(user) and not is_super_ceo(current):
        flash("Vous ne pouvez pas modifier le Super CEO.", "error")
        return redirect(url_for("admin_users", q=request.form.get("q", "").strip(), filter=request.form.get("filter", "all")))
    email = (request.form.get("admin_edit_email") or request.form.get("email", "")).strip().lower()
    username = (request.form.get("admin_edit_username") or request.form.get("username", "")).strip()
    full_name = (request.form.get("admin_edit_full_name") or request.form.get("full_name", "")).strip()
    phone = (request.form.get("admin_edit_phone") or request.form.get("phone", "")).strip()
    password = request.form.get("admin_edit_password") or request.form.get("password", "")
    requested_role = request.form.get("admin_edit_role") or request.form.get("role", user["role"])
    role = normalize_role_value(requested_role)
    if role not in ROLE_HIERARCHY:
        role = ROLE_ADMINISTRATOR
    if not email or not username:
        flash("Email et nom d'utilisateur sont requis.", "error")
        return redirect(url_for("admin_users", q=request.form.get("q", "").strip(), filter=request.form.get("filter", "all"), edit_admin=uid))
    if role in {ROLE_CEO, ROLE_SUPER_CEO} and not is_permanent_ceo(current):
        flash("Seul l'utilisateur goldaura peut attribuer le rôle CEO.", "error")
        return redirect(url_for("admin_users", q=request.form.get("q", "").strip(), filter=request.form.get("filter", "all"), edit_admin=uid))
    if not can_change_user_role(current, user, role):
        flash("Vous ne pouvez pas attribuer ce rôle.", "error")
        return redirect(url_for("admin_users", q=request.form.get("q", "").strip(), filter=request.form.get("filter", "all"), edit_admin=uid))
    try:
        if phone and not is_valid_moroccan_phone(phone):
            flash("Numéro de téléphone marocain invalide.", "error")
        else:
            phone_e164 = normalize_phone_value(phone) if phone else ''

            if password:
                db.execute(
                    "UPDATE users SET email=?, username=?, full_name=?, phone=?, password_hash=?, role=?, is_admin=? WHERE id=?",
                    (
                        email,
                        username,
                        full_name,
                        phone_e164,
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
                        phone_e164,
                        role,
                        1 if role in {ROLE_ADMINISTRATOR, ROLE_CEO, ROLE_SUPER_CEO} else 0,
                        uid,
                    ),
                )
            db.commit()
            try:
                new = db.execute('SELECT * FROM users WHERE id=?', (uid,)).fetchone()
                record_audit(actor=current_user(), action='edit_user', entity_type='user', entity_id=uid, old_value=dict(user) if user else None, new_value=dict(new) if new else None, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
            except Exception:
                pass
            flash("Profil utilisateur mis à jour.", "success")
    except sqlite3.IntegrityError:
        flash("Email ou nom d'utilisateur déjà utilisé.", "error")
    return redirect(url_for("admin_users", q=request.form.get("q", "").strip(), filter=request.form.get("filter", "all"), edit_admin=uid))


@admin_bp.route("/admin/users/client/add", methods=["POST"])
@ceo_required
def admin_users_client_add():
    db = get_db()
    current = current_user()
    email = request.form.get("email", "").strip().lower()
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    full_name = request.form.get("full_name", "").strip()
    phone = request.form.get("phone", "").strip()
    role = ROLE_CUSTOMER
    if not can_assign_role(current, role):
        flash("Vous n'avez pas l'autorisation d'assigner ce rôle.", "error")
        return redirect(url_for("admin_users", q=request.form.get("q", "").strip(), filter=request.form.get("filter", "all")))
    if not email or not username or not password:
        flash("Email, nom d'utilisateur et mot de passe sont requis.", "error")
        return redirect(url_for("admin_users", q=request.form.get("q", "").strip(), filter=request.form.get("filter", "all")))
    try:
        if phone and not is_valid_moroccan_phone(phone):
            flash("Numéro de téléphone marocain invalide.", "error")
        else:
            phone_e164 = normalize_phone_value(phone) if phone else ''

            db.execute(
                "INSERT INTO users(email,username,password_hash,full_name,phone,role,is_admin,is_active) VALUES (?,?,?,?,?,?,?,1)",
                (
                    email,
                    username,
                    generate_password_hash(password),
                    full_name,
                    phone_e164,
                    role,
                    0,
                ),
            )
            db.commit()
            try:
                new = db.execute('SELECT * FROM users WHERE email=?', (email,)).fetchone()
                record_audit(actor=current_user(), action='create_user', entity_type='user', entity_id=new['id'] if new else None, new_value={'email': email, 'username': username, 'role': role}, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
            except Exception:
                pass
            flash("Utilisateur ajouté.", "success")
    except sqlite3.IntegrityError:
        flash("Email ou nom d'utilisateur déjà utilisé.", "error")
    return redirect(url_for("admin_users", q=request.form.get("q", "").strip(), filter=request.form.get("filter", "all")))


@admin_bp.route("/admin/users/client/<int:uid>/edit", methods=["POST"])
@ceo_required
def admin_users_client_edit(uid):
    db = get_db()
    current = current_user()
    user = db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not user:
        flash("Utilisateur introuvable.", "error")
        return redirect(url_for("admin_users", q=request.form.get("q", "").strip(), filter=request.form.get("filter", "all")))
    if is_super_ceo(user) and not is_super_ceo(current):
        flash("Vous ne pouvez pas modifier le Super CEO.", "error")
        return redirect(url_for("admin_users", q=request.form.get("q", "").strip(), filter=request.form.get("filter", "all")))
    email = (request.form.get("client_edit_email") or request.form.get("email", "")).strip().lower()
    username = (request.form.get("client_edit_username") or request.form.get("username", "")).strip()
    full_name = (request.form.get("client_edit_full_name") or request.form.get("full_name", "")).strip()
    phone = (request.form.get("client_edit_phone") or request.form.get("phone", "")).strip()
    password = request.form.get("client_edit_password") or request.form.get("password", "")
    role = ROLE_CUSTOMER
    if not email or not username:
        flash("Email et nom d'utilisateur sont requis.", "error")
        return redirect(url_for("admin_users", q=request.form.get("q", "").strip(), filter=request.form.get("filter", "all"), edit_client=uid))
    if not can_change_user_role(current, user, role):
        flash("Vous ne pouvez pas attribuer ce rôle.", "error")
        return redirect(url_for("admin_users", q=request.form.get("q", "").strip(), filter=request.form.get("filter", "all"), edit_client=uid))
    try:
        if phone and not is_valid_moroccan_phone(phone):
            flash("Numéro de téléphone marocain invalide.", "error")
        else:
            phone_e164 = normalize_phone_value(phone) if phone else ''

            if password:
                db.execute(
                    "UPDATE users SET email=?, username=?, full_name=?, phone=?, password_hash=?, role=?, is_admin=? WHERE id=?",
                    (
                        email,
                        username,
                        full_name,
                        phone_e164,
                        generate_password_hash(password),
                        role,
                        0,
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
                        phone_e164,
                        role,
                        0,
                        uid,
                    ),
                )
            db.commit()
            try:
                new = db.execute('SELECT * FROM users WHERE id=?', (uid,)).fetchone()
                record_audit(actor=current_user(), action='edit_user', entity_type='user', entity_id=uid, old_value=dict(user) if user else None, new_value=dict(new) if new else None, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
            except Exception:
                pass
            flash("Profil utilisateur mis à jour.", "success")
    except sqlite3.IntegrityError:
        flash("Email ou nom d'utilisateur déjà utilisé.", "error")
    return redirect(url_for("admin_users", q=request.form.get("q", "").strip(), filter=request.form.get("filter", "all"), edit_client=uid))


@admin_bp.route("/admin/settings", methods=["GET", "POST"])
@ceo_required
def admin_settings():
    db = get_db()
    if request.method == "POST":
        try:
            old_settings = get_settings()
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
            notification_system_errors = _coerce_bool(form.get("notification_system_errors"), default=False)
            notification_security_alerts = _coerce_bool(form.get("notification_security_alerts"), default=False)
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
            notification_system_errors_flag = 1 if notification_system_errors else 0
            notification_security_alerts_flag = 1 if notification_security_alerts else 0
            product_stock_management_flag = 1 if product_stock_management else 0
            product_out_of_stock_flag = 1 if product_out_of_stock else 0

            existing = db.execute("SELECT id FROM settings LIMIT 1").fetchone()
            if existing:
                db.execute(
                    "UPDATE settings SET shop_name=?, shop_logo=COALESCE(?, shop_logo), shop_favicon=COALESCE(?, shop_favicon), shop_email=?, shop_phone=?, shop_whatsapp=?, shop_address=?, shop_currency=?, shop_timezone=?, shop_language=?, theme_primary=?, theme_secondary=?, theme_admin=?, login_background=COALESCE(?, login_background), admin_logo=COALESCE(?, admin_logo), checkout_guest=?, checkout_require_account=?, checkout_cash_on_delivery=?, checkout_bank_transfer=?, checkout_min_amount=?, shipping_threshold_eur=?, shipping_fee_eur=?, shipping_city_pricing=?, shipping_unknown_city_fee=?, shipping_delay=?, security_password=?, security_username=?, security_2fa=?, security_session_timeout=?, smtp_shop_email=?, smtp_host=?, smtp_port=?, smtp_username=?, smtp_password=?, smtp_sender=?, instagram_url=?, maintenance_mode_enabled=?, maintenance_message=?, maintenance_end_at=?, notification_new_order=?, notification_cancelled_order=?, notification_low_stock=?, notification_new_customer=?, notification_login_failure=?, notification_system_errors=?, notification_security_alerts=?, product_default_stock=?, product_stock_management=?, product_out_of_stock=?, product_default_image=COALESCE(?, product_default_image) WHERE id=?",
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
                        notification_system_errors_flag,
                        notification_security_alerts_flag,
                        product_default_stock,
                        product_stock_management_flag,
                        product_out_of_stock_flag,
                        upload_paths["product_default_image"],
                        existing["id"],
                    ),
                )
            else:
                db.execute(
                    "INSERT INTO settings(shop_name, shop_logo, shop_favicon, shop_email, shop_phone, shop_whatsapp, shop_address, shop_currency, shop_timezone, shop_language, theme_primary, theme_secondary, theme_admin, login_background, admin_logo, checkout_guest, checkout_require_account, checkout_cash_on_delivery, checkout_bank_transfer, checkout_min_amount, shipping_threshold_eur, shipping_fee_eur, shipping_city_pricing, shipping_unknown_city_fee, shipping_delay, security_password, security_username, security_2fa, security_session_timeout, smtp_shop_email, smtp_host, smtp_port, smtp_username, smtp_password, smtp_sender, instagram_url, maintenance_mode_enabled, maintenance_message, maintenance_end_at, notification_new_order, notification_cancelled_order, notification_low_stock, notification_new_customer, notification_login_failure, notification_system_errors, notification_security_alerts, product_default_stock, product_stock_management, product_out_of_stock, product_default_image) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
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
                        notification_system_errors_flag,
                        notification_security_alerts_flag,
                        product_default_stock,
                        product_stock_management_flag,
                        product_out_of_stock_flag,
                        upload_paths["product_default_image"] or "",
                    ),
                )
            db.commit()
            try:
                new_settings = get_settings()
                record_audit(actor=current_user(), action='update_settings', entity_type='settings', entity_id=existing['id'] if existing else None, old_value=old_settings, new_value=new_settings, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
            except Exception:
                pass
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


@admin_bp.route("/admin/categories", methods=["GET", "POST"])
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
                    try:
                        new = db.execute("SELECT * FROM categories WHERE name=?", (name,)).fetchone()
                        record_audit(actor=current_user(), action='create_category', entity_type='category', entity_id=new['id'] if new else None, new_value=dict(new) if new else None, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
                    except Exception:
                        pass
                    flash("Catégorie ajoutée.", "success")
                except sqlite3.IntegrityError:
                    flash("Cette catégorie existe déjà.", "error")
        elif action == "edit":
            cid = request.form.get("category_id")
            name = request.form.get("name", "").strip()
            if cid and name:
                try:
                    old = db.execute("SELECT * FROM categories WHERE id=?", (int(cid),)).fetchone()
                    db.execute("UPDATE categories SET name=? WHERE id=?", (name, int(cid)))
                    db.commit()
                    try:
                        new = db.execute("SELECT * FROM categories WHERE id=?", (int(cid),)).fetchone()
                        record_audit(actor=current_user(), action='edit_category', entity_type='category', entity_id=int(cid), old_value=dict(old) if old else None, new_value=dict(new) if new else None, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
                    except Exception:
                        pass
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
                    old = db.execute("SELECT * FROM categories WHERE id=?", (cid,)).fetchone()
                    db.execute("DELETE FROM categories WHERE id=?", (cid,))
                    db.commit()
                    try:
                        record_audit(actor=current_user(), action='delete_category', entity_type='category', entity_id=cid, old_value=dict(old) if old else None, new_value=None, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
                    except Exception:
                        pass
                    flash("Catégorie supprimée.", "success")
        return redirect(url_for("admin_categories", q=query))

    categories = get_categories(db)
    if query:
        categories = [c for c in categories if query.lower() in c["name"].lower()]
    return render_template("admin_categories.html", categories=categories, q=query)


@admin_bp.route("/admin/users/add", methods=["POST"])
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
        if phone and not is_valid_moroccan_phone(phone):
            flash("Numéro de téléphone marocain invalide.", "error")
        else:
            db = get_db()
            phone_value = normalize_phone_value(phone) if phone else ''
            db.execute(
                "INSERT INTO users(email,username,password_hash,full_name,phone,role,is_admin,is_active) VALUES (?,?,?,?,?,?,?,1)",
                (
                    email,
                    username,
                    generate_password_hash(password),
                    full_name,
                    phone_value,
                    role,
                    1 if role in {ROLE_ADMINISTRATOR, ROLE_CEO, ROLE_SUPER_CEO} else 0,
                ),
            )
            db.commit()
            try:
                new = db.execute('SELECT * FROM users WHERE email=?', (email,)).fetchone()
                record_audit(actor=current_user(), action='create_user', entity_type='user', entity_id=new['id'] if new else None, new_value={'email': email, 'username': username}, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
            except Exception:
                pass
            flash("Utilisateur ajouté.", "success")
    except sqlite3.IntegrityError:
        flash("Email ou nom d'utilisateur déjà utilisé.", "error")
    return redirect(url_for("admin_users"))


@admin_bp.route("/admin/users/<int:uid>/edit", methods=["POST"])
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
        if phone and not is_valid_moroccan_phone(phone):
            flash("Numéro de téléphone marocain invalide.", "error")
        else:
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


@admin_bp.route("/admin/users/<int:uid>/toggle-admin", methods=["POST"])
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
    if is_permanent_ceo(user):
        flash("Le compte permanent du CEO (goldaura) ne peut pas être modifié.", "error")
        return redirect(url_for("admin_users"))
    if is_super_ceo(user) and not is_super_ceo(current):
        flash("Le rôle du Super CEO ne peut être modifié.", "error")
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
    try:
        record_audit(actor=current_user(), action='toggle_admin_role', entity_type='user', entity_id=uid, old_value={'role': user['role']}, new_value={'role': target_role}, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
    except Exception:
        pass
    flash("Rôle utilisateur mis à jour.", "success")
    return redirect(url_for("admin_users"))


@admin_bp.route("/admin/users/<int:uid>/toggle-status", methods=["POST"])
@ceo_required
def admin_users_toggle_status(uid):
    current = current_user()
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not user:
        flash("Utilisateur introuvable.", "error")
    elif is_permanent_ceo(user):
        flash("Le compte permanent du CEO (goldaura) ne peut pas être désactivé.", "error")
    elif is_super_ceo(user) and not is_super_ceo(current):
        flash("Le Super CEO ne peut pas être désactivé.", "error")
    elif current and current["id"] == uid:
        flash("Vous ne pouvez pas modifier votre propre statut.", "error")
    elif not can_manage_user(current, user):
        flash("Action non autorisée.", "error")
    else:
        db.execute("UPDATE users SET is_active=? WHERE id=?", (0 if user["is_active"] else 1, uid))
        db.commit()
        try:
            record_audit(actor=current_user(), action='toggle_user_status', entity_type='user', entity_id=uid, old_value={'is_active': user['is_active']}, new_value={'is_active': 0 if user['is_active'] else 1}, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
        except Exception:
            pass
        flash("Statut de compte mis à jour.", "success")
    return redirect(url_for("admin_users"))


@admin_bp.route("/admin/users/<int:uid>/details")
@ceo_required
def admin_users_details(uid):
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not user or user["role"] != ROLE_CUSTOMER:
        return jsonify({"ok": False, "error": "Client non trouvé"}), 404

    order_stats = db.execute(
        "SELECT COUNT(*) AS total_orders, COALESCE(SUM(total_eur), 0) AS total_spent FROM orders WHERE user_id=?",
        (uid,),
    ).fetchone()
    favorite_count = db.execute("SELECT COUNT(*) AS count FROM favorites WHERE user_id=?", (uid,)).fetchone()["count"]
    last_order = db.execute(
        "SELECT created_at FROM orders WHERE user_id=? ORDER BY created_at DESC LIMIT 1",
        (uid,),
    ).fetchone()

    # format phone for display
    phone_display = format_moroccan_phone(user.get("phone", "") or "")

    return jsonify({
        "ok": True,
        "id": user["id"],
        "email": user["email"],
        "username": user["username"],
        "full_name": user["full_name"],
        "phone": phone_display,
        "status": "Actif" if user["is_active"] else "Désactivé",
        "created_at": user["created_at"],
        "total_orders": order_stats["total_orders"],
        "total_spent": int(order_stats["total_spent"] or 0),
        "last_order_date": last_order["created_at"] if last_order else None,
        "favorite_count": favorite_count,
        "avatar_url": "",
    })


@admin_bp.route("/admin/users/<int:uid>/delete", methods=["POST"])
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
    except Exception:
        app.logger.exception("Error deleting user")
        flash("An unexpected error occurred.", "error")
        return redirect(url_for("admin.admin_users"))


@admin_bp.route("/customer/<int:uid>")
@_admin_required
def admin_customer_view(uid):
    """Display read-only customer profile with order history"""
    db = get_db()
    
    # Get customer user info
    customer = db.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    if not customer or customer['role'] == ROLE_ADMINISTRATOR or customer['role'] == ROLE_CEO or customer['role'] == ROLE_SUPER_CEO:
        flash("Client non trouvé.", "error")
        return redirect(url_for("admin.admin_users"))
    
    # Calculate stats: total orders and total spent
    order_stats = db.execute(
        "SELECT COUNT(*) as total_orders, COALESCE(SUM(total_eur), 0) as total_spent FROM orders WHERE user_id=?",
        (uid,)
    ).fetchone()
    
    # Get order history
    orders = db.execute(
        """
        SELECT o.id, o.full_name, o.phone, o.email, o.address, o.city, o.zip, o.country,
               o.total_eur, o.shipping_fee_eur, o.payment_method, o.payment_status, 
               o.status, o.tracking_number, o.created_at
        FROM orders o
        WHERE o.user_id=?
        ORDER BY o.created_at DESC
        """,
        (uid,)
    ).fetchall()
    
    return render_template(
        "admin_customer_profile.html",
        customer=customer,
        total_orders=order_stats['total_orders'],
        total_spent=order_stats['total_spent'],
        orders=orders
    )


@admin_bp.route("/history")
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


@admin_bp.route("/admin/orders/<int:oid>")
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


@admin_bp.route("/admin/orders/<int:oid>/status", methods=["GET", "POST"])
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
        old_status = order['status']
        actor = current_user()
        actor_id = actor["id"] if actor is not None and hasattr(actor, "__getitem__") else None
        update_order_status(
            oid,
            new_status,
            new_payment_status,
            changed_by=actor_id,
            notes="Statut mis à jour depuis l'administration",
        )
        flash("Statut de la commande et du paiement mis à jour.", "success")
        try:
            record_audit(actor=actor, action='update_order_status', entity_type='order', entity_id=oid, old_value={'status': old_status, 'payment_status': order['payment_status']}, new_value={'status': new_status, 'payment_status': new_payment_status}, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
        except Exception:
            pass
        # send cancelled notification
        try:
            settings = get_settings()
            if new_status == 'cancelled' and settings.get('notification_cancelled_order'):
                cfg = get_smtp_settings(get_settings)
                admin_email = settings.get('smtp_shop_email')
                subject = '❌ Commande annulée - GOLD Aura'
                order_link = url_for('admin_order_view', oid=oid, _external=True)
                html = f"""
                <html><body>
                  <h3>Commande annulée</h3>
                  <p>Numéro : <strong>#{oid}</strong></p>
                  <p>Statut précédent : <strong>{old_status}</strong></p>
                  <p>Statut actuel : <strong>{new_status}</strong></p>
                  <p><a href=\"{order_link}\">Voir la commande</a></p>
                </body></html>
                """
                send_smtp_message(cfg, admin_email, subject, f"Commande #{oid} annulée", html=html)
        except Exception:
            pass
        return redirect(url_for("admin_order_view", oid=oid))
    # fetch history entries
    history = db.execute("SELECT * FROM order_status_history WHERE order_id=? ORDER BY id ASC", (oid,)).fetchall()
    # fetch user info
    user = None
    if order['user_id']:
        user = db.execute('SELECT * FROM users WHERE id=?', (order['user_id'],)).fetchone()
    return render_template(
        "admin_order_status.html",
        order=order,
        status_options=STATUS_OPTIONS,
        payment_status_options=PAYMENT_STATUS_OPTIONS,
        history=history,
        user=user,
    )


@admin_bp.route('/admin/orders/<int:oid>/note', methods=['POST'])
@admin_required
def admin_order_note(oid):
    db = get_db()
    order = db.execute('SELECT * FROM orders WHERE id=?', (oid,)).fetchone()
    if not order:
        return jsonify({'ok': False, 'error': 'Order not found'}), 404
    data = request.get_json() or {}
    note = data.get('note', '').strip()
    if not note:
        return jsonify({'ok': False, 'error': 'Note empty'}), 400
    actor = current_user()
    actor_id = actor['id'] if actor else None
    try:
        from services.shop_service import record_order_status_history
        record_order_status_history(oid, order['status'], order.get('payment_status'), changed_by=actor_id, notes=note)
        return jsonify({'ok': True})
    except Exception as e:
        db.rollback()
        return jsonify({'ok': False, 'error': str(e)}), 500


@admin_bp.route("/admin/orders/<int:oid>/invoice")
@admin_required
def admin_order_invoice(oid):
    db = get_db()
    missing_pdf_dependencies = refresh_invoice_pdf_dependency_state()
    order = db.execute(
        "SELECT o.*, u.username AS user_username, u.email AS user_email, u.full_name AS user_full_name "
        "FROM orders o LEFT JOIN users u ON o.user_id = u.id WHERE o.id = ?",
        (oid,),
    ).fetchone()
    if not order:
        abort(404)
    items = db.execute(
        "SELECT oi.*, p.image AS product_image "
        "FROM order_items oi LEFT JOIN products p ON oi.product_id = p.id "
        "WHERE oi.order_id = ?",
        (oid,),
    ).fetchall()
    try:
        record_audit(actor=current_user(), action='view_invoice', entity_type='order', entity_id=oid, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
    except Exception:
        pass
    pdf_url = url_for('admin_order_invoice_pdf', oid=oid)
    return render_template(
        "admin_order_invoice.html",
        order=order,
        items=items,
        pdf_url=pdf_url,
        missing_pdf_dependencies=missing_pdf_dependencies,
    )


@admin_bp.route("/admin/orders/<int:oid>/invoice.pdf")
@admin_required
def admin_order_invoice_pdf(oid):
    db = get_db()
    refresh_invoice_pdf_dependency_state()
    order = db.execute("SELECT * FROM orders WHERE id=?", (oid,)).fetchone()
    if not order:
        abort(404)
    items = db.execute(
        "SELECT oi.*, p.image AS product_image "
        "FROM order_items oi LEFT JOIN products p ON oi.product_id = p.id "
        "WHERE oi.order_id = ?",
        (oid,),
    ).fetchall()

    try:
        pdf_io = generate_invoice_pdf_bytes(order, items)
        pdf_io.seek(0)
    except ImportError as exc:
        app.logger.warning('Invoice PDF generation failed: %s', exc)
        flash(str(exc), 'error')
        return redirect(url_for('admin.admin_order_invoice', oid=oid))

    try:
        record_audit(actor=current_user(), action='Download invoice', entity_type='order', entity_id=oid, old_value=None, new_value=None, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
    except Exception:
        pass

    return send_file(pdf_io, mimetype='application/pdf', download_name=f'invoice-{oid}.pdf', as_attachment=True)


@admin_bp.route("/admin/orders/<int:oid>/delete", methods=["POST"])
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


@admin_bp.route("/admin/stock/<int:pid>", methods=["POST"])
@admin_required
def admin_stock(pid):
    stock = int(request.form["stock"])
    db = get_db()
    db.execute("UPDATE products SET stock=? WHERE id=?", (stock, pid))
    db.commit()
    return redirect(url_for("admin"))


@admin_bp.route("/admin/prices", methods=["POST"])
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
            updates.append((price_value, old_price_value, p['id']))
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


@admin_bp.route("/admin/shipping")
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


@admin_bp.route("/admin/shipping/draft/save", methods=["POST"])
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
                (shipping_city_id or existing["shipping_city_id"], city or existing["city"], fee_value, int(deleted), draft_id),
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


@admin_bp.route("/admin/shipping/publish", methods=["POST"])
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
                errors.append(f"Impossible de publier le code postal {draft['postal_code']}")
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
        try:
            record_audit(actor=current_user(), action='publish_shipping_changes', entity_type='shipping', entity_id=None, new_value=None, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
        except Exception:
            pass
        flash("Modifications publiées.", "success")
    return redirect(url_for("admin_shipping"))


@admin_bp.route("/admin/shipping/draft/discard", methods=["POST"])
@admin_required
def admin_shipping_draft_discard():
    db = get_db()
    db.execute("DELETE FROM shipping_drafts")
    db.execute("DELETE FROM shipping_postal_code_drafts")
    db.execute("DELETE FROM settings_drafts")
    db.commit()
    flash("Brouillon supprimé.", "success")
    return redirect(url_for("admin_shipping"))


@admin_bp.route("/admin/shipping/city/add", methods=["POST"])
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
        try:
            new = db.execute("SELECT * FROM shipping_cities WHERE city=?", (city,)).fetchone()
            record_audit(actor=current_user(), action='create_shipping_city', entity_type='shipping_city', entity_id=new['id'] if new else None, new_value=dict(new) if new else None, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
        except Exception:
            pass
        flash("Ville de livraison ajoutée.", "success")
    except sqlite3.IntegrityError:
        flash("Cette ville existe déjà.", "error")
    return redirect(url_for("admin_shipping"))


@admin_bp.route("/admin/shipping/city/<int:cid>/update", methods=["POST"])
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
        try:
            old = db.execute('SELECT * FROM shipping_cities WHERE id=?', (cid,)).fetchone()
            new = db.execute('SELECT * FROM shipping_cities WHERE id=?', (cid,)).fetchone()
            record_audit(actor=current_user(), action='update_shipping_city', entity_type='shipping_city', entity_id=cid, old_value=dict(old) if old else None, new_value=dict(new) if new else None, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
        except Exception:
            pass
        flash("Ville de livraison mise à jour.", "success")
    except sqlite3.IntegrityError:
        flash("Cette ville existe déjà.", "error")
    return redirect(url_for("admin_shipping"))


@admin_bp.route("/admin/shipping/city/<int:cid>/delete", methods=["POST"])
@admin_required
def admin_shipping_city_delete(cid):
    db = get_db()
    db.execute("DELETE FROM shipping_cities WHERE id=?", (cid,))
    db.commit()
    try:
        record_audit(actor=current_user(), action='delete_shipping_city', entity_type='shipping_city', entity_id=cid, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
    except Exception:
        pass
    flash("Ville de livraison supprimée.", "success")
    return redirect(url_for("admin_shipping"))


@admin_bp.route("/admin/price/<int:pid>", methods=["POST"])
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


@admin_bp.route("/admin/product/<int:pid>/draft/save", methods=["POST"])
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


@admin_bp.route("/admin/product/<int:pid>/draft/discard", methods=["POST"])
@admin_required
def admin_product_draft_discard(pid):
    db = get_db()
    db.execute("DELETE FROM product_drafts WHERE product_id=?", (pid,))
    db.commit()
    try:
        record_audit(actor=current_user(), action='discard_product_draft', entity_type='product_draft', entity_id=pid, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
    except Exception:
        pass
    flash("Brouillon supprimé.", "success")
    return redirect(url_for("admin"))


@admin_bp.route("/admin/product/add", methods=["GET", "POST"])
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
    uploads = request.files.getlist("image_files")
    image = request.form.get("image", "").strip()
    gallery = []
    for upload in uploads:
        if upload and getattr(upload, "filename", None):
            saved = save_media_upload(upload, ALLOWED_IMAGE_EXTENSIONS, target_dir=UPLOADS_DIR, max_size=MAX_IMAGE_SIZE)
            if saved is None:
                flash("Format d'image non autorisé ou taille invalide.", "error")
                return redirect(url_for("admin_product_add"))
            gallery.append(saved)
    if not gallery and image:
        gallery = [img.strip() for img in image.split(",") if img.strip()]
    if gallery:
        image = gallery[0]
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
        cur = db.execute(
            "INSERT INTO products(slug,name,category,category_id,price_eur,old_price_eur,image,description,stock) VALUES (?,?,?,?,?,?,?,?,?)",
            (slug, name, category_name, int(category_id) if category_id else None, price_value, old_price_value, image, description, stock_value),
        )
        product_id = cur.lastrowid
        if gallery:
            color_cur = db.execute(
                "INSERT INTO product_colors(product_id,name,price_eur,old_price_eur,stock,is_default) VALUES (?,?,?,?,?,1)",
                (product_id, "Standard", price_value, old_price_value, stock_value),
            )
            color_id = color_cur.lastrowid
            for idx, path in enumerate(gallery):
                db.execute(
                    "INSERT INTO product_images(product_id,image_path,sort_order) VALUES (?,?,?)",
                    (product_id, path, idx),
                )
                db.execute(
                    "INSERT INTO product_color_images(product_color_id,image_path,sort_order) VALUES (?,?,?)",
                    (color_id, path, idx),
                )
        db.commit()
        # record audit
        try:
            new = db.execute("SELECT * FROM products WHERE slug=?", (slug,)).fetchone()
            record_audit(actor=current_user(), action='create_product', entity_type='product', entity_id=new['id'] if new else None, old_value=None, new_value=dict(new) if new else None, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
        except Exception:
            pass
        flash("Produit ajouté.", "success")
    except sqlite3.IntegrityError:
        flash("Le slug existe déjà.", "error")
    return redirect(url_for("admin"))


@admin_bp.route("/admin/product/<int:pid>/edit", methods=["GET", "POST"])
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
    uploads = request.files.getlist("image_files")
    image = request.form.get("image", "").strip() or product["image"]
    gallery = []
    for upload in uploads:
        if upload and getattr(upload, "filename", None):
            saved = save_media_upload(upload, ALLOWED_IMAGE_EXTENSIONS, target_dir=UPLOADS_DIR, max_size=MAX_IMAGE_SIZE)
            if saved is None:
                flash("Format d'image non autorisé ou taille invalide.", "error")
                return redirect(url_for("admin_product_edit", pid=pid))
            gallery.append(saved)
    if not gallery and image:
        gallery = [img.strip() for img in image.split(",") if img.strip()]
    if gallery:
        image = gallery[0]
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

        if gallery:
            color_row = db.execute(
                "SELECT id FROM product_colors WHERE product_id=? AND is_default=1 LIMIT 1",
                (pid,),
            ).fetchone()
            color_id = None
            if color_row:
                color_id = color_row["id"]
                db.execute(
                    "UPDATE product_colors SET price_eur=?,old_price_eur=?,stock=? WHERE id=?",
                    (price_value, old_price_value, stock_value, color_id),
                )
            else:
                color_cur = db.execute(
                    "INSERT INTO product_colors(product_id,name,price_eur,old_price_eur,stock,is_default) VALUES (?,?,?,?,?,1)",
                    (pid, "Standard", price_value, old_price_value, stock_value),
                )
                color_id = color_cur.lastrowid
            if color_id is not None:
                db.execute("DELETE FROM product_images WHERE product_id=?", (pid,))
                db.execute("DELETE FROM product_color_images WHERE product_color_id=?", (color_id,))
                for idx, path in enumerate(gallery):
                    db.execute(
                        "INSERT INTO product_images(product_id,image_path,sort_order) VALUES (?,?,?)",
                        (pid, path, idx),
                    )
                    db.execute(
                        "INSERT INTO product_color_images(product_color_id,image_path,sort_order) VALUES (?,?,?)",
                        (color_id, path, idx),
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

        # record audit
        try:
            old = dict(product)
            db.commit()
            new = db.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
            record_audit(actor=current_user(), action='edit_product', entity_type='product', entity_id=pid, old_value=old, new_value=dict(new) if new else None, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
        except Exception:
            db.rollback()
            flash("Erreur lors de l'enregistrement de l'audit.", "warning")
            return redirect(url_for("admin"))
        flash("Produit mis à jour.", "success")
    except sqlite3.IntegrityError:
        flash("Le slug existe déjà.", "error")
    return redirect(url_for("admin"))


@admin_bp.route("/admin/product/<int:pid>/delete", methods=["POST"])
@admin_required
def admin_product_delete(pid):
    db = get_db()
    old = db.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
    db.execute("DELETE FROM products WHERE id=?", (pid,))
    db.commit()
    try:
        record_audit(actor=current_user(), action='delete_product', entity_type='product', entity_id=pid, old_value=dict(old) if old else None, new_value=None, ip_address=request.remote_addr, user_agent=request.headers.get('User-Agent'), request_url=request.path)
    except Exception:
        pass
    flash("Produit supprimé.", "success")
    return redirect(url_for("admin"))
