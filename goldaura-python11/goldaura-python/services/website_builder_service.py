import json
from copy import deepcopy

from database.db import get_db


def _json_dumps(value):
    return json.dumps(value, ensure_ascii=False)


def _json_loads(value, fallback):
    if not value:
        return deepcopy(fallback)
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return deepcopy(fallback)


BUILDER_ARCHITECTURE = {
    "folder_structure": [
        {
            "path": "blueprints/admin/routes.py",
            "purpose": "Admin builder workspace and JSON APIs for pages, components, versions, and publish flow.",
        },
        {
            "path": "services/website_builder_service.py",
            "purpose": "Builder domain service, registry synchronization, page snapshots, drafts, versions, and future publish orchestration.",
        },
        {
            "path": "templates/admin_website_builder.html",
            "purpose": "Visual editor shell with live preview, page navigator, component library, and properties panel.",
        },
        {
            "path": "static/js/admin_website_builder.js",
            "purpose": "Client-side preview selection, page switching, and property inspection without changing the public storefront.",
        },
        {
            "path": "static/css/admin.css",
            "purpose": "Scoped builder workspace styles so the new editor does not affect the existing admin UI.",
        },
        {
            "path": "database/db.py",
            "purpose": "Persistent builder tables for pages, versions, reusable components, templates, publications, and media assets.",
        },
    ],
    "database_models": [
        {
            "name": "website_builder_pages",
            "purpose": "Canonical storefront page registry with route, endpoint, grouping, and preview metadata.",
        },
        {
            "name": "website_builder_page_versions",
            "purpose": "Immutable page snapshots storing the full component tree as JSON for draft, published, and archived states.",
        },
        {
            "name": "website_builder_component_defs",
            "purpose": "Reusable component definitions with editable property schema, default props, icon, and category.",
        },
        {
            "name": "website_builder_section_templates",
            "purpose": "Prebuilt reusable sections/templates that can later be inserted into any page.",
        },
        {
            "name": "website_builder_publications",
            "purpose": "Publish ledger used for instant go-live, rollback targets, and audit-friendly release history.",
        },
        {
            "name": "website_builder_media_assets",
            "purpose": "Shared media library for images, videos, SVG, icons, and PDFs with metadata for reuse.",
        },
    ],
    "api_endpoints": [
        {"method": "GET", "path": "/admin/website-builder", "purpose": "Open the builder workspace."},
        {"method": "GET", "path": "/admin/website-builder/api/pages", "purpose": "List editable pages and draft/publish state."},
        {"method": "GET", "path": "/admin/website-builder/api/pages/<page_key>", "purpose": "Load one page snapshot, version history, and preview data."},
        {"method": "GET", "path": "/admin/website-builder/api/components", "purpose": "Load reusable component definitions and property schema."},
    ],
    "storage_strategy": [
        "Public pages stay rendered by existing templates for now; builder content is stored separately until publish integration is enabled.",
        "Component instances live inside page version JSON so every draft/published version is self-contained and rollback-safe.",
        "Drafts are represented by latest page versions with status='draft'; publishing creates a new publication record pointing to the chosen version.",
        "Reusable sections/templates are stored independently so future pages can insert them without duplicating schema logic.",
    ],
    "publish_flow": [
        "Editor saves to a draft version.",
        "Validation and diffing happen before publish.",
        "Publish points the page to a specific immutable version.",
        "Rollback simply republishes an older version without rewriting data.",
    ],
    "performance_notes": [
        "Cache published page snapshots by page_key.",
        "Lazy-load media metadata and large preview payloads.",
        "Keep component definitions normalized and page instances versioned as JSON.",
        "Use publication lookups + page/version indexes to avoid scanning history on every request.",
    ],
}


COMPONENT_LIBRARY = [
    {
        "key": "announcement_bar",
        "name": "Announcement Bar",
        "category": "Navigation & Promo",
        "icon": "bi-megaphone",
        "description": "Scrolling or static service messages above the header.",
        "supports_children": False,
        "editable_props": [
            {"key": "items", "label": "Messages", "type": "list", "responsive": False},
            {"key": "autoplay", "label": "Auto Scroll", "type": "boolean", "responsive": False},
            {"key": "background", "label": "Background", "type": "color", "responsive": True},
            {"key": "text_color", "label": "Text Color", "type": "color", "responsive": True},
        ],
        "default_props": {
            "items": ["Livraison offerte", "Cuir d'exception", "Façonné à la main"],
            "autoplay": True,
            "background": "#111111",
            "text_color": "#f7f3ea",
            "visibility": {"desktop": True, "tablet": True, "mobile": True},
        },
    },
    {
        "key": "navbar",
        "name": "Navbar",
        "category": "Navigation & Promo",
        "icon": "bi-layout-text-sidebar",
        "description": "Primary navigation shell for logo, links, utilities, and account actions.",
        "supports_children": True,
        "editable_props": [
            {"key": "logo_text", "label": "Logo Text", "type": "text", "responsive": False},
            {"key": "links", "label": "Navigation Links", "type": "list", "responsive": False},
            {"key": "glass_effect", "label": "Glass Effect", "type": "boolean", "responsive": True},
            {"key": "spacing", "label": "Spacing", "type": "spacing", "responsive": True},
        ],
        "default_props": {
            "logo_text": "GOLD Aura",
            "links": ["Accueil", "Boutique", "À propos", "Contact"],
            "glass_effect": True,
            "spacing": {"top": 24, "bottom": 24, "left": 24, "right": 24},
            "visibility": {"desktop": True, "tablet": True, "mobile": True},
        },
    },
    {
        "key": "hero",
        "name": "Hero",
        "category": "Marketing",
        "icon": "bi-stars",
        "description": "Primary hero with eyebrow, headline, media, CTA, and overlay controls.",
        "supports_children": False,
        "editable_props": [
            {"key": "eyebrow", "label": "Eyebrow", "type": "text", "responsive": False},
            {"key": "headline", "label": "Headline", "type": "text", "responsive": True},
            {"key": "subheadline", "label": "Subheadline", "type": "textarea", "responsive": True},
            {"key": "media", "label": "Background Media", "type": "media", "responsive": False},
            {"key": "cta", "label": "CTA", "type": "link", "responsive": False},
            {"key": "overlay", "label": "Overlay", "type": "range", "responsive": True},
        ],
        "default_props": {
            "eyebrow": "Collection 2026",
            "headline": "L'élégance dorée, pensée pour durer.",
            "subheadline": "Une fondation builder prête pour le futur éditeur visuel.",
            "media": "",
            "cta": {"label": "Découvrir", "url": "/boutique"},
            "overlay": 30,
            "visibility": {"desktop": True, "tablet": True, "mobile": True},
        },
    },
    {
        "key": "product_grid",
        "name": "Product Grid",
        "category": "Commerce",
        "icon": "bi-grid-3x3-gap",
        "description": "Collection or boutique grid powered by products, categories, and filters.",
        "supports_children": True,
        "editable_props": [
            {"key": "title", "label": "Title", "type": "text", "responsive": False},
            {"key": "source", "label": "Data Source", "type": "select", "responsive": False},
            {"key": "columns", "label": "Columns", "type": "range", "responsive": True},
            {"key": "show_filters", "label": "Show Filters", "type": "boolean", "responsive": False},
        ],
        "default_props": {
            "title": "Collection",
            "source": "catalog",
            "columns": {"desktop": 4, "tablet": 2, "mobile": 1},
            "show_filters": True,
            "visibility": {"desktop": True, "tablet": True, "mobile": True},
        },
    },
    {
        "key": "collection_carousel",
        "name": "Collection Carousel",
        "category": "Commerce",
        "icon": "bi-collection",
        "description": "Reusable product showcase with heading, subtitle, and curated products.",
        "supports_children": True,
        "editable_props": [
            {"key": "title", "label": "Title", "type": "text", "responsive": False},
            {"key": "subtitle", "label": "Subtitle", "type": "text", "responsive": False},
            {"key": "max_items", "label": "Max Items", "type": "range", "responsive": False},
            {"key": "autoplay", "label": "Autoplay", "type": "boolean", "responsive": False},
        ],
        "default_props": {
            "title": "Sélection signature",
            "subtitle": "Collections éditoriales",
            "max_items": 8,
            "autoplay": False,
            "visibility": {"desktop": True, "tablet": True, "mobile": True},
        },
    },
    {
        "key": "gallery",
        "name": "Gallery",
        "category": "Media",
        "icon": "bi-images",
        "description": "Image or mixed-media gallery with captions and lightbox-ready assets.",
        "supports_children": False,
        "editable_props": [
            {"key": "items", "label": "Media Items", "type": "list", "responsive": False},
            {"key": "layout", "label": "Layout", "type": "select", "responsive": True},
            {"key": "radius", "label": "Border Radius", "type": "range", "responsive": True},
        ],
        "default_props": {
            "items": [],
            "layout": "masonry",
            "radius": 24,
            "visibility": {"desktop": True, "tablet": True, "mobile": True},
        },
    },
    {
        "key": "testimonial_stack",
        "name": "Testimonials",
        "category": "Social Proof",
        "icon": "bi-chat-quote",
        "description": "Structured testimonials with rating, author, and visual style controls.",
        "supports_children": False,
        "editable_props": [
            {"key": "title", "label": "Title", "type": "text", "responsive": False},
            {"key": "items", "label": "Testimonials", "type": "list", "responsive": False},
            {"key": "alignment", "label": "Alignment", "type": "select", "responsive": True},
        ],
        "default_props": {
            "title": "Ce que nos clientes disent",
            "items": [],
            "alignment": "center",
            "visibility": {"desktop": True, "tablet": True, "mobile": True},
        },
    },
    {
        "key": "faq",
        "name": "FAQ",
        "category": "Support",
        "icon": "bi-question-circle",
        "description": "Expandable frequently asked questions with reusable content blocks.",
        "supports_children": False,
        "editable_props": [
            {"key": "title", "label": "Title", "type": "text", "responsive": False},
            {"key": "items", "label": "Questions", "type": "list", "responsive": False},
            {"key": "icon_style", "label": "Icon Style", "type": "select", "responsive": False},
        ],
        "default_props": {
            "title": "Questions fréquentes",
            "items": [],
            "icon_style": "plus",
            "visibility": {"desktop": True, "tablet": True, "mobile": True},
        },
    },
    {
        "key": "contact_section",
        "name": "Contact Section",
        "category": "Support",
        "icon": "bi-envelope-paper",
        "description": "Contact block with copy, channels, form settings, and map/media slot.",
        "supports_children": False,
        "editable_props": [
            {"key": "title", "label": "Title", "type": "text", "responsive": False},
            {"key": "body", "label": "Body", "type": "textarea", "responsive": False},
            {"key": "channels", "label": "Channels", "type": "list", "responsive": False},
        ],
        "default_props": {
            "title": "Contact",
            "body": "Une section prête pour connecter le futur formulaire et les canaux de contact.",
            "channels": ["Email", "Téléphone", "WhatsApp"],
            "visibility": {"desktop": True, "tablet": True, "mobile": True},
        },
    },
    {
        "key": "newsletter",
        "name": "Newsletter",
        "category": "Marketing",
        "icon": "bi-envelope-open-heart",
        "description": "Email capture section with copy, CTA, and visual style tokens.",
        "supports_children": False,
        "editable_props": [
            {"key": "title", "label": "Title", "type": "text", "responsive": False},
            {"key": "body", "label": "Body", "type": "textarea", "responsive": False},
            {"key": "button_label", "label": "Button Label", "type": "text", "responsive": False},
        ],
        "default_props": {
            "title": "Recevez nos pièces en avant-première",
            "body": "Section newsletter prête pour le futur éditeur inline.",
            "button_label": "S'inscrire",
            "visibility": {"desktop": True, "tablet": True, "mobile": True},
        },
    },
    {
        "key": "footer",
        "name": "Footer",
        "category": "Navigation & Promo",
        "icon": "bi-layout-text-window-reverse",
        "description": "Footer links, contact info, social links, and legal content.",
        "supports_children": True,
        "editable_props": [
            {"key": "columns", "label": "Columns", "type": "list", "responsive": False},
            {"key": "socials", "label": "Social Links", "type": "list", "responsive": False},
            {"key": "background", "label": "Background", "type": "color", "responsive": True},
        ],
        "default_props": {
            "columns": ["Navigation", "Conciergerie", "Suivez-nous"],
            "socials": ["Instagram", "Facebook", "TikTok"],
            "background": "#0f0f0f",
            "visibility": {"desktop": True, "tablet": True, "mobile": True},
        },
    },
]


SECTION_TEMPLATES = [
    {
        "template_key": "luxury_home_hero",
        "name": "Luxury Hero",
        "category": "Landing",
        "description": "Hero with eyebrow, editorial headline, CTA, and background media slot.",
        "preview_label": "Hero + CTA",
        "schema": {
            "component": "hero",
            "label": "Hero",
            "props": {
                "eyebrow": "Collection 2026",
                "headline": "L'élégance dorée, pensée pour durer.",
                "subheadline": "Une base prête pour l'éditeur visuel future.",
                "cta": {"label": "Découvrir", "url": "/boutique"},
            },
        },
    },
    {
        "template_key": "collection_editorial_strip",
        "name": "Collection Editorial Strip",
        "category": "Commerce",
        "description": "Curated carousel section for featured collections or seasonal edits.",
        "preview_label": "Carousel",
        "schema": {
            "component": "collection_carousel",
            "label": "Collection Carousel",
            "props": {
                "title": "Sélection signature",
                "subtitle": "Collections éditoriales",
            },
        },
    },
    {
        "template_key": "faq_support_stack",
        "name": "FAQ Support Stack",
        "category": "Support",
        "description": "FAQ section ready for policy, shipping, and concierge content.",
        "preview_label": "FAQ",
        "schema": {
            "component": "faq",
            "label": "FAQ",
            "props": {"title": "Questions fréquentes"},
        },
    },
]


DEFAULT_PAGE_BLUEPRINTS = [
    {
        "page_key": "home",
        "title": "Homepage",
        "endpoint": "index",
        "route_rule": "/",
        "preview_url": "/",
        "group_name": "Storefront",
        "page_kind": "static",
        "is_system": 1,
        "is_protected": 0,
        "schema": {
            "page_key": "home",
            "sections": [
                {"id": "home-announcement", "component": "announcement_bar", "label": "Announcement Bar", "props": {"items": ["Livraison offerte", "Cuir d'exception", "Édition limitée"]}},
                {"id": "home-navbar", "component": "navbar", "label": "Navbar", "props": {"logo_text": "GOLD Aura"}},
                {"id": "home-hero", "component": "hero", "label": "Hero", "props": {"eyebrow": "Collection 2026", "headline": "L'élégance dorée, pensée pour durer.", "subheadline": "Fondation visuelle prête pour le futur builder.", "cta": {"label": "Découvrir", "url": "/boutique"}}},
                {"id": "home-collections", "component": "collection_carousel", "label": "Featured Collections", "props": {"title": "Sélection signature", "subtitle": "Collections éditoriales"}},
                {"id": "home-newsletter", "component": "newsletter", "label": "Newsletter", "props": {"title": "Recevez nos pièces en avant-première", "button_label": "S'inscrire"}},
                {"id": "home-footer", "component": "footer", "label": "Footer", "props": {"columns": ["Navigation", "Conciergerie", "Suivez-nous"]}},
            ],
        },
    },
    {
        "page_key": "about",
        "title": "About Page",
        "endpoint": "about",
        "route_rule": "/a-propos",
        "preview_url": "/a-propos",
        "group_name": "Storefront",
        "page_kind": "static",
        "is_system": 1,
        "is_protected": 0,
        "schema": {
            "page_key": "about",
            "sections": [
                {"id": "about-navbar", "component": "navbar", "label": "Navbar", "props": {}},
                {"id": "about-story", "component": "hero", "label": "Story Intro", "props": {"eyebrow": "Maison", "headline": "Le geste d'un artisan, l'audace d'une maison.", "subheadline": "Cette structure pourra remplacer les éditeurs spécifiques existants quand la couche publish sera activée."}},
                {"id": "about-gallery", "component": "gallery", "label": "Gallery", "props": {"layout": "editorial"}},
                {"id": "about-testimonials", "component": "testimonial_stack", "label": "Testimonials", "props": {"title": "Nos valeurs vues par nos clientes"}},
                {"id": "about-footer", "component": "footer", "label": "Footer", "props": {}},
            ],
        },
    },
    {
        "page_key": "boutique",
        "title": "Boutique",
        "endpoint": "boutique",
        "route_rule": "/boutique",
        "preview_url": "/boutique",
        "group_name": "Storefront",
        "page_kind": "catalog",
        "is_system": 1,
        "is_protected": 0,
        "schema": {
            "page_key": "boutique",
            "sections": [
                {"id": "shop-navbar", "component": "navbar", "label": "Navbar", "props": {}},
                {"id": "shop-hero", "component": "hero", "label": "Catalog Hero", "props": {"eyebrow": "Collection", "headline": "Boutique", "subheadline": "Source de données branchée sur le catalogue existant."}},
                {"id": "shop-grid", "component": "product_grid", "label": "Product Grid", "props": {"title": "Collection", "source": "catalog", "show_filters": True}},
                {"id": "shop-footer", "component": "footer", "label": "Footer", "props": {}},
            ],
        },
    },
    {
        "page_key": "contact",
        "title": "Contact",
        "endpoint": "contact",
        "route_rule": "/contact",
        "preview_url": "/contact",
        "group_name": "Support",
        "page_kind": "static",
        "is_system": 1,
        "is_protected": 0,
        "schema": {
            "page_key": "contact",
            "sections": [
                {"id": "contact-navbar", "component": "navbar", "label": "Navbar", "props": {}},
                {"id": "contact-section", "component": "contact_section", "label": "Contact Section", "props": {"title": "Contact", "body": "Le formulaire et les canaux existants seront branchés dans la prochaine étape."}},
                {"id": "contact-faq", "component": "faq", "label": "FAQ", "props": {"title": "Avant de nous écrire"}},
                {"id": "contact-footer", "component": "footer", "label": "Footer", "props": {}},
            ],
        },
    },
]


def sync_builder_foundation(db=None):
    db = db or get_db()

    for component in COMPONENT_LIBRARY:
        db.execute(
            """
            INSERT INTO website_builder_component_defs(
                component_key, name, category, icon, description, schema_json, default_props_json, supports_children, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            ON CONFLICT(component_key) DO UPDATE SET
                name=excluded.name,
                category=excluded.category,
                icon=excluded.icon,
                description=excluded.description,
                schema_json=excluded.schema_json,
                default_props_json=excluded.default_props_json,
                supports_children=excluded.supports_children,
                updated_at=CURRENT_TIMESTAMP
            """,
            (
                component["key"],
                component["name"],
                component["category"],
                component["icon"],
                component["description"],
                _json_dumps(component["editable_props"]),
                _json_dumps(component["default_props"]),
                1 if component.get("supports_children") else 0,
            ),
        )

    for template in SECTION_TEMPLATES:
        db.execute(
            """
            INSERT INTO website_builder_section_templates(
                template_key, name, category, description, preview_label, schema_json, is_system, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, 1, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            ON CONFLICT(template_key) DO UPDATE SET
                name=excluded.name,
                category=excluded.category,
                description=excluded.description,
                preview_label=excluded.preview_label,
                schema_json=excluded.schema_json,
                updated_at=CURRENT_TIMESTAMP
            """,
            (
                template["template_key"],
                template["name"],
                template["category"],
                template["description"],
                template["preview_label"],
                _json_dumps(template["schema"]),
            ),
        )

    for page in DEFAULT_PAGE_BLUEPRINTS:
        db.execute(
            """
            INSERT INTO website_builder_pages(
                page_key, endpoint, route_rule, title, group_name, preview_url, page_kind, is_system, is_protected, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            ON CONFLICT(page_key) DO UPDATE SET
                endpoint=excluded.endpoint,
                route_rule=excluded.route_rule,
                title=excluded.title,
                group_name=excluded.group_name,
                preview_url=excluded.preview_url,
                page_kind=excluded.page_kind,
                is_system=excluded.is_system,
                is_protected=excluded.is_protected,
                updated_at=CURRENT_TIMESTAMP
            """,
            (
                page["page_key"],
                page["endpoint"],
                page["route_rule"],
                page["title"],
                page["group_name"],
                page["preview_url"],
                page["page_kind"],
                page["is_system"],
                page["is_protected"],
            ),
        )
        page_row = db.execute(
            "SELECT id FROM website_builder_pages WHERE page_key=?",
            (page["page_key"],),
        ).fetchone()
        version_exists = db.execute(
            "SELECT 1 FROM website_builder_page_versions WHERE page_id=? LIMIT 1",
            (page_row["id"],),
        ).fetchone()
        if not version_exists:
            db.execute(
                """
                INSERT INTO website_builder_page_versions(
                    page_id, version_number, status, schema_json, notes, created_by, base_version_id, published_at, created_at
                )
                VALUES (?, 1, 'published', ?, 'Initial foundation snapshot', NULL, NULL, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """,
                (page_row["id"], _json_dumps(page["schema"])),
            )
            version_row = db.execute(
                "SELECT id FROM website_builder_page_versions WHERE page_id=? AND version_number=1",
                (page_row["id"],),
            ).fetchone()
            db.execute(
                """
                INSERT INTO website_builder_publications(
                    page_id, version_id, published_by, rollback_from_version_id, notes, published_at
                )
                VALUES (?, ?, NULL, NULL, 'Initial foundation publication', CURRENT_TIMESTAMP)
                """,
                (page_row["id"], version_row["id"]),
            )

    db.commit()


def get_builder_component_library(db=None):
    db = db or get_db()
    sync_builder_foundation(db)
    rows = db.execute(
        """
        SELECT component_key, name, category, icon, description, schema_json, default_props_json, supports_children
        FROM website_builder_component_defs
        ORDER BY category COLLATE NOCASE, name COLLATE NOCASE
        """
    ).fetchall()
    components = []
    for row in rows:
        components.append(
            {
                "key": row["component_key"],
                "name": row["name"],
                "category": row["category"],
                "icon": row["icon"],
                "description": row["description"],
                "editable_props": _json_loads(row["schema_json"], []),
                "default_props": _json_loads(row["default_props_json"], {}),
                "supports_children": bool(row["supports_children"]),
            }
        )
    return components


def get_builder_pages(db=None):
    db = db or get_db()
    sync_builder_foundation(db)
    pages = db.execute(
        """
        SELECT
            p.*,
            MAX(CASE WHEN v.status='draft' THEN v.version_number END) AS latest_draft_version,
            MAX(CASE WHEN v.status='published' THEN v.version_number END) AS latest_published_version,
            COUNT(v.id) AS version_count
        FROM website_builder_pages p
        LEFT JOIN website_builder_page_versions v ON v.page_id = p.id
        GROUP BY p.id
        ORDER BY p.group_name COLLATE NOCASE, p.title COLLATE NOCASE
        """
    ).fetchall()
    return [
        {
            "id": row["id"],
            "page_key": row["page_key"],
            "title": row["title"],
            "endpoint": row["endpoint"],
            "route_rule": row["route_rule"],
            "preview_url": row["preview_url"],
            "group_name": row["group_name"],
            "page_kind": row["page_kind"],
            "is_system": bool(row["is_system"]),
            "is_protected": bool(row["is_protected"]),
            "latest_draft_version": row["latest_draft_version"],
            "latest_published_version": row["latest_published_version"],
            "version_count": row["version_count"],
            "has_draft": row["latest_draft_version"] is not None,
        }
        for row in pages
    ]


def _component_lookup(db=None):
    components = get_builder_component_library(db=db)
    return {component["key"]: component for component in components}


def _merge_component_props(default_props, instance_props):
    merged = deepcopy(default_props or {})
    for key, value in (instance_props or {}).items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            nested = deepcopy(merged[key])
            nested.update(value)
            merged[key] = nested
        else:
            merged[key] = value
    return merged


def _build_preview_lines(props):
    preview_lines = []
    for key in ("eyebrow", "headline", "title", "subtitle", "body", "subheadline"):
        value = props.get(key)
        if isinstance(value, str) and value.strip():
            preview_lines.append(value.strip())
        if len(preview_lines) == 2:
            break
    items = props.get("items")
    if len(preview_lines) < 2 and isinstance(items, list) and items:
        preview_lines.append(f"{len(items)} item(s)")
    cta = props.get("cta")
    if len(preview_lines) < 2 and isinstance(cta, dict) and cta.get("label"):
        preview_lines.append(f"CTA: {cta['label']}")
    return preview_lines


def _normalize_sections(schema, components_by_key):
    sections = []
    for index, section in enumerate(schema.get("sections", []), start=1):
        component_key = section.get("component")
        definition = components_by_key.get(component_key, {})
        merged_props = _merge_component_props(definition.get("default_props", {}), section.get("props", {}))
        sections.append(
            {
                "id": section.get("id") or f"section-{index}",
                "position": index,
                "component_key": component_key,
                "component_name": definition.get("name", component_key),
                "category": definition.get("category", "Custom"),
                "icon": definition.get("icon", "bi-square"),
                "label": section.get("label") or definition.get("name", component_key),
                "props": merged_props,
                "editable_props": definition.get("editable_props", []),
                "supports_children": definition.get("supports_children", False),
                "preview_lines": _build_preview_lines(merged_props),
                "visibility": merged_props.get(
                    "visibility",
                    {"desktop": True, "tablet": True, "mobile": True},
                ),
            }
        )
    return sections


def get_builder_page_snapshot(page_key, db=None):
    db = db or get_db()
    sync_builder_foundation(db)
    page = db.execute(
        "SELECT * FROM website_builder_pages WHERE page_key=?",
        (page_key,),
    ).fetchone()
    if page is None:
        page = db.execute(
            "SELECT * FROM website_builder_pages ORDER BY id ASC LIMIT 1"
        ).fetchone()
    if page is None:
        return {}

    versions = db.execute(
        """
        SELECT id, version_number, status, schema_json, notes, created_at, published_at, base_version_id
        FROM website_builder_page_versions
        WHERE page_id=?
        ORDER BY version_number DESC, id DESC
        """,
        (page["id"],),
    ).fetchall()

    latest_draft = next((row for row in versions if row["status"] == "draft"), None)
    latest_published = next((row for row in versions if row["status"] == "published"), None)
    active_version = latest_draft or latest_published or (versions[0] if versions else None)
    schema = _json_loads(active_version["schema_json"] if active_version else "", {"sections": []})
    components_by_key = _component_lookup(db=db)
    sections = _normalize_sections(schema, components_by_key)

    publication = db.execute(
        """
        SELECT version_id, published_at, notes
        FROM website_builder_publications
        WHERE page_id=?
        ORDER BY id DESC
        LIMIT 1
        """,
        (page["id"],),
    ).fetchone()

    return {
        "page": {
            "id": page["id"],
            "page_key": page["page_key"],
            "title": page["title"],
            "endpoint": page["endpoint"],
            "route_rule": page["route_rule"],
            "preview_url": page["preview_url"],
            "group_name": page["group_name"],
            "page_kind": page["page_kind"],
            "is_system": bool(page["is_system"]),
            "is_protected": bool(page["is_protected"]),
        },
        "active_version": {
            "id": active_version["id"] if active_version else None,
            "version_number": active_version["version_number"] if active_version else None,
            "status": active_version["status"] if active_version else "draft",
            "notes": active_version["notes"] if active_version else "",
            "created_at": active_version["created_at"] if active_version else "",
            "published_at": active_version["published_at"] if active_version else "",
        },
        "publication": {
            "version_id": publication["version_id"] if publication else None,
            "published_at": publication["published_at"] if publication else None,
            "notes": publication["notes"] if publication else "",
        },
        "versions": [
            {
                "id": row["id"],
                "version_number": row["version_number"],
                "status": row["status"],
                "notes": row["notes"],
                "created_at": row["created_at"],
                "published_at": row["published_at"],
                "base_version_id": row["base_version_id"],
            }
            for row in versions
        ],
        "sections": sections,
        "section_count": len(sections),
        "component_count": len({section["component_key"] for section in sections}),
    }


def get_builder_foundation_data(db=None):
    db = db or get_db()
    sync_builder_foundation(db)
    return {
        "architecture": deepcopy(BUILDER_ARCHITECTURE),
        "pages": get_builder_pages(db=db),
        "components": get_builder_component_library(db=db),
        "templates": [
            {
                "template_key": template["template_key"],
                "name": template["name"],
                "category": template["category"],
                "description": template["description"],
                "preview_label": template["preview_label"],
            }
            for template in SECTION_TEMPLATES
        ],
    }
