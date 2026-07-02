from database.db import get_db


def get_about_page(db=None):
    db = db or get_db()
    about = db.execute("SELECT * FROM about_page ORDER BY id ASC LIMIT 1").fetchone()
    if not about:
        db.execute(
            "INSERT INTO about_page(title, subtitle, summary, alternate_summary, image_url, video_url, media_type, media_file, highlighted_value, values_list, font_family, title_size, subtitle_size, summary_size, paragraph_size, value_size, title_color, subtitle_color, text_color, background_color, value_color, alignment, max_width, spacing, paragraph_spacing, animation, animation_duration, text_align) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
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
                "Artisanat|Dorure|Exclusivité|Émotion",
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
                "left",
            ),
        )
        db.commit()
        about = db.execute("SELECT * FROM about_page ORDER BY id ASC LIMIT 1").fetchone()
    paragraphs = db.execute(
        "SELECT id, title, content, image_url FROM about_paragraphs WHERE about_page_id = ? ORDER BY sort_order ASC",
        (about["id"],),
    ).fetchall()
    if not paragraphs:
        default_paragraphs = [
            {
                "title": "Notre héritage",
                "content": "Depuis sa création, GOLD Aura célèbre l'élégance intemporelle à travers une maroquinerie d'exception. Chaque pièce est imaginée comme un bijou : pensée pour durer, façonnée pour briller.",
                "image_url": "",
            },
            {
                "title": "Savoir-faire",
                "content": "Nos ateliers conjuguent savoir-faire artisanal et matériaux nobles — cuirs pleine fleur, chaînes plaquées or, finitions polies à la main.",
                "image_url": "",
            },
            {
                "title": "Service sur mesure",
                "content": "Nous sommes fiers de proposer un service client personnalisé, avec des conseils sur mesure et une livraison rapide dans tout le pays.",
                "image_url": "",
            },
        ]
        for index, paragraph in enumerate(default_paragraphs):
            db.execute(
                "INSERT INTO about_paragraphs(about_page_id, title, content, image_url, sort_order) VALUES (?,?,?,?,?)",
                (about["id"], paragraph["title"], paragraph["content"], paragraph["image_url"], index),
            )
        db.commit()
        paragraphs = db.execute(
            "SELECT id, title, content, image_url FROM about_paragraphs WHERE about_page_id = ? ORDER BY sort_order ASC",
            (about["id"],),
        ).fetchall()
    values = db.execute(
        "SELECT icon, title, description FROM about_values WHERE about_page_id = ? ORDER BY sort_order ASC",
        (about["id"],),
    ).fetchall()
    if not values:
        fallback_values = [
            {"icon": "bi-star-fill", "title": "Artisanat", "description": "Des finitions précises par des artisans d'exception."},
            {"icon": "bi-droplet-fill", "title": "Dorure", "description": "Touches dorées élégantes pour un raffinement ultime."},
            {"icon": "bi-patch-check-fill", "title": "Exclusivité", "description": "Collections limitées créées pour des moments rares."},
        ]
        values = fallback_values
    raw_values_list = about["values_list"] or ""
    return {
        "id": about["id"],
        "title": about["title"],
        "subtitle": about["subtitle"],
        "summary": about["summary"],
        "alternate_summary": about["alternate_summary"],
        "image_url": about["image_url"],
        "video_url": about["video_url"],
        "media_type": about["media_type"] or "image",
        "media_file": about["media_file"],
        "highlighted_value": about["highlighted_value"],
        "values": [
            {"icon": row["icon"], "title": row["title"], "description": row["description"]}
            for row in values
        ] if values else [{"icon": "bi-star-fill", "title": value, "description": ""} for value in raw_values_list.split("|") if value.strip()],
        "values_list_raw": raw_values_list,
        "font_family": about["font_family"],
        "title_size": about["title_size"],
        "subtitle_size": about["subtitle_size"],
        "summary_size": about["summary_size"],
        "paragraph_size": about["paragraph_size"],
        "value_size": about["value_size"],
        "title_color": about["title_color"],
        "subtitle_color": about["subtitle_color"],
        "text_color": about["text_color"],
        "background_color": about["background_color"],
        "value_color": about["value_color"],
        "alignment": about["alignment"],
        "max_width": about["max_width"],
        "spacing": about["spacing"],
        "paragraph_spacing": about["paragraph_spacing"],
        "animation": about["animation"],
        "animation_duration": about["animation_duration"],
        "text_align": about["text_align"],
        "paragraphs": [
            {
                "id": row["id"],
                "title": row["title"],
                "content": row["content"],
                "image_url": row["image_url"],
            }
            for row in paragraphs
        ],
    }


def get_home_hero(db=None):
    db = db or get_db()
    hero = db.execute("SELECT * FROM home_hero ORDER BY id ASC LIMIT 1").fetchone()
    if not hero:
        db.execute(
            "INSERT INTO home_hero(eyebrow, headline, highlight, subheadline, button_text, button_url, background_url, background_video_url, text_position, overlay_opacity, text_color, button_color, animation, text_transform) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (
                "Collection 2026",
                "GOLD Aura — L'Élégance dorée",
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
            ),
        )
        db.commit()
        hero = db.execute("SELECT * FROM home_hero ORDER BY id ASC LIMIT 1").fetchone()
    return {
        "id": hero["id"],
        "eyebrow": hero["eyebrow"],
        "headline": hero["headline"],
        "highlight": hero["highlight"],
        "subheadline": hero["subheadline"],
        "button_text": hero["button_text"],
        "button_url": hero["button_url"],
        "background_url": hero["background_url"],
        "background_video_url": hero["background_video_url"],
        "text_position": hero["text_position"],
        "overlay_opacity": hero["overlay_opacity"],
        "text_color": hero["text_color"],
        "button_color": hero["button_color"],
        "animation": hero["animation"],
        "text_transform": hero["text_transform"],
    }
