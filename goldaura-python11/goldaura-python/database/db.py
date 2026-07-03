import os
import sqlite3
import sys
import threading
from contextlib import contextmanager
from flask import g, has_app_context
from werkzeug.security import generate_password_hash

APP_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(APP_DIR, 'instance', 'goldaura.db')
ROW_FACTORY = sqlite3.Row
_DB_INIT_LOCK = threading.RLock()
_INITIALIZED_DB_PATHS = set()


def _connect_db(db_path, *, check_same_thread=False):
    db = sqlite3.connect(db_path, detect_types=sqlite3.PARSE_DECLTYPES, check_same_thread=check_same_thread)
    db.row_factory = ROW_FACTORY
    db.execute('PRAGMA foreign_keys = ON')
    return db


def get_db_path():
    app_module = sys.modules.get('app')
    if app_module is not None and hasattr(app_module, 'DB_PATH') and getattr(app_module, 'DB_PATH'):
        return getattr(app_module, 'DB_PATH')
    return DB_PATH


def ensure_db_initialized(force=False):
    db_path = get_db_path()
    if not force and db_path in _INITIALIZED_DB_PATHS:
        return
    with _DB_INIT_LOCK:
        if not force and db_path in _INITIALIZED_DB_PATHS:
            return
        init_db()


def get_db():
    db_path = get_db_path()
    ensure_db_initialized()
    if has_app_context():
        if 'db' not in g:
            # create a per-request connection and store it on `g`
            # allow check_same_thread=False to be compatible with some threaded setups
            g.db = _connect_db(db_path, check_same_thread=False)
        return g.db

    # Outside an application context (scripts/tests), return a fresh autocommit connection.
    db = _connect_db(db_path, check_same_thread=False)
    db.isolation_level = None
    return db


def close_db(_=None):
    if has_app_context():
        db = g.pop('db', None)
        if db is not None:
            try:
                db.close()
            except Exception:
                pass
        return
    # Nothing to do outside app context


@contextmanager
def transaction():
    db = get_db()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise


def init_db():
    db_path = get_db_path()
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    con = sqlite3.connect(db_path)

    def _ensure_homepage_section_columns(connection):
        columns = {row[1] for row in connection.execute("PRAGMA table_info(homepage_sections)").fetchall()}
        if "max_products" not in columns:
            connection.execute("ALTER TABLE homepage_sections ADD COLUMN max_products INTEGER NOT NULL DEFAULT 0")

    def _ensure_user_columns(connection):
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        if "users" not in tables:
            return
        columns = {row[1] for row in connection.execute("PRAGMA table_info(users)").fetchall()}
        if "is_verified" not in columns:
            connection.execute("ALTER TABLE users ADD COLUMN is_verified INTEGER DEFAULT 0")
        if "phone" not in columns:
            connection.execute("ALTER TABLE users ADD COLUMN phone TEXT")
        if "birthday" not in columns:
            connection.execute("ALTER TABLE users ADD COLUMN birthday TEXT")
        if "country" not in columns:
            connection.execute("ALTER TABLE users ADD COLUMN country TEXT")
        if "address" not in columns:
            connection.execute("ALTER TABLE users ADD COLUMN address TEXT")
        if "city" not in columns:
            connection.execute("ALTER TABLE users ADD COLUMN city TEXT")
        if "postal_code" not in columns:
            connection.execute("ALTER TABLE users ADD COLUMN postal_code TEXT")
        if "email_orders" not in columns:
            connection.execute("ALTER TABLE users ADD COLUMN email_orders INTEGER DEFAULT 1")
        if "email_promo" not in columns:
            connection.execute("ALTER TABLE users ADD COLUMN email_promo INTEGER DEFAULT 1")
        if "newsletter" not in columns:
            connection.execute("ALTER TABLE users ADD COLUMN newsletter INTEGER DEFAULT 1")
        if "sms_notifications" not in columns:
            connection.execute("ALTER TABLE users ADD COLUMN sms_notifications INTEGER DEFAULT 0")

    def _ensure_settings_columns(connection):
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        if "settings" not in tables:
            return
        columns = {row[1] for row in connection.execute("PRAGMA table_info(settings)").fetchall()}
        if "notification_system_errors" not in columns:
            connection.execute("ALTER TABLE settings ADD COLUMN notification_system_errors INTEGER NOT NULL DEFAULT 0")
        if "notification_security_alerts" not in columns:
            connection.execute("ALTER TABLE settings ADD COLUMN notification_security_alerts INTEGER NOT NULL DEFAULT 0")

    def _ensure_order_tracking_columns(connection):
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        if "orders" not in tables:
            return
        order_columns = {row[1] for row in connection.execute("PRAGMA table_info(orders)").fetchall()}
        if "tracking_number" not in order_columns:
            connection.execute("ALTER TABLE orders ADD COLUMN tracking_number TEXT")
        if "estimated_delivery" not in order_columns:
            connection.execute("ALTER TABLE orders ADD COLUMN estimated_delivery TEXT")
        if "last_status_update" not in order_columns:
            connection.execute("ALTER TABLE orders ADD COLUMN last_status_update TEXT")

    def _ensure_product_variant_tables(connection):
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        if "product_colors" not in tables:
            connection.execute('''
            CREATE TABLE product_colors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL,
                name TEXT NOT NULL DEFAULT 'Standard',
                sku TEXT,
                price_eur INTEGER,
                old_price_eur INTEGER,
                stock INTEGER NOT NULL DEFAULT 0,
                is_default INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY(product_id) REFERENCES products(id) ON DELETE CASCADE,
                UNIQUE(product_id, name)
            )
            ''')
        if "product_images" not in tables:
            connection.execute('''
            CREATE TABLE product_images (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL,
                image_path TEXT NOT NULL,
                sort_order INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY(product_id) REFERENCES products(id) ON DELETE CASCADE
            )
            ''')
        if "product_color_images" not in tables:
            connection.execute('''
            CREATE TABLE product_color_images (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_color_id INTEGER NOT NULL,
                image_path TEXT NOT NULL,
                sort_order INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY(product_color_id) REFERENCES product_colors(id) ON DELETE CASCADE
            )
            ''')
        if "product_variants" not in tables:
            connection.execute('''
            CREATE TABLE product_variants (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL,
                color_id INTEGER,
                size TEXT,
                sku TEXT,
                price_eur INTEGER,
                old_price_eur INTEGER,
                stock INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY(product_id) REFERENCES products(id) ON DELETE CASCADE,
                FOREIGN KEY(color_id) REFERENCES product_colors(id) ON DELETE SET NULL
            )
            ''')

    def _ensure_about_page_columns(connection):
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        if "about_page" not in tables:
            return
        columns = {row[1] for row in connection.execute("PRAGMA table_info(about_page)").fetchall()}
        if "cta_title" not in columns:
            connection.execute("ALTER TABLE about_page ADD COLUMN cta_title TEXT DEFAULT 'L''élégance intemporelle commence ici.'")
        if "cta_text" not in columns:
            connection.execute("ALTER TABLE about_page ADD COLUMN cta_text TEXT DEFAULT 'Découvrez la collection, vivez l’expérience du luxe à chaque détail.'")
        if "cta_button_text" not in columns:
            connection.execute("ALTER TABLE about_page ADD COLUMN cta_button_text TEXT DEFAULT 'Découvrir la Collection'")
        if "cta_button_url" not in columns:
            connection.execute("ALTER TABLE about_page ADD COLUMN cta_button_url TEXT DEFAULT '/boutique'")

    def _migrate_product_media(connection):
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        if "product_colors" not in tables or "product_images" not in tables:
            return
        existing_colors = connection.execute("SELECT COUNT(*) AS count FROM product_colors").fetchone()[0]
        if existing_colors > 0:
            return
        # Use a cursor so we can inspect column names and support both sqlite3.Row and tuple results.
        cursor = connection.execute("SELECT id, image, stock, price_eur, old_price_eur FROM products")
        columns = [c[0] for c in cursor.description] if cursor.description else []
        # Determine indices for tuple access if needed
        def _col_index(name):
            try:
                return columns.index(name)
            except ValueError:
                return None

        id_index = _col_index("id")
        image_index = _col_index("image")
        stock_index = _col_index("stock")
        price_index = _col_index("price_eur")
        old_price_index = _col_index("old_price_eur")

        def get_value(row, key, index):
            try:
                # Try dict-like access first (sqlite3.Row supports this)
                return row[key]
            except (TypeError, KeyError, IndexError):
                # Fallback to index-based access for tuples
                if index is None:
                    return None
                return row[index]

        products = cursor.fetchall()
        for product in products:
            image_values = get_value(product, "image", image_index) or ""
            images = [img.strip() for img in str(image_values).split(",") if img and img.strip()]
            prod_id = get_value(product, "id", id_index)
            prod_price = get_value(product, "price_eur", price_index)
            prod_old_price = get_value(product, "old_price_eur", old_price_index)
            prod_stock = get_value(product, "stock", stock_index)

            color_id = connection.execute(
                "INSERT INTO product_colors(product_id,name,price_eur,old_price_eur,stock,is_default) VALUES (?,?,?,?,?,1)",
                (prod_id, "Standard", prod_price, prod_old_price, prod_stock),
            ).lastrowid
            for idx, img in enumerate(images):
                connection.execute(
                    "INSERT INTO product_images(product_id,image_path,sort_order) VALUES (?,?,?)",
                    (prod_id, img, idx),
                )
                connection.execute(
                    "INSERT INTO product_color_images(product_color_id,image_path,sort_order) VALUES (?,?,?)",
                    (color_id, img, idx),
                )

    def _ensure_order_status_history_table(connection):
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        if "order_status_history" in tables:
            return
        connection.execute('''
        CREATE TABLE order_status_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            status TEXT NOT NULL,
            payment_status TEXT,
            changed_at TEXT DEFAULT CURRENT_TIMESTAMP,
            changed_by INTEGER,
            notes TEXT,
            FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE
        )
        ''')

    def _ensure_audit_logs_columns(connection):
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
        if "audit_logs" not in tables:
            connection.execute('''
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                username TEXT,
                role TEXT,
                actor_id INTEGER,
                actor_username TEXT,
                target_id INTEGER,
                target_username TEXT,
                old_role TEXT,
                new_role TEXT,
                action TEXT NOT NULL,
                entity_type TEXT,
                entity_id TEXT,
                old_value TEXT,
                new_value TEXT,
                details TEXT,
                ip_address TEXT,
                user_agent TEXT,
                request_url TEXT,
                severity TEXT DEFAULT 'info',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            ''')
            return
        existing_columns = {row[1] for row in connection.execute("PRAGMA table_info(audit_logs)").fetchall()}
        migrations = [
            ("severity", "TEXT DEFAULT 'info'"),
            ("user_id", "INTEGER"),
            ("username", "TEXT"),
            ("role", "TEXT"),
            ("actor_id", "INTEGER"),
            ("actor_username", "TEXT"),
            ("target_id", "INTEGER"),
            ("target_username", "TEXT"),
            ("old_role", "TEXT"),
            ("new_role", "TEXT"),
            ("entity_type", "TEXT"),
            ("old_value", "TEXT"),
            ("new_value", "TEXT"),
            ("details", "TEXT"),
            ("ip_address", "TEXT"),
            ("user_agent", "TEXT"),
            ("request_url", "TEXT"),
            ("created_at", "TEXT DEFAULT CURRENT_TIMESTAMP"),
        ]
        for name, sql_type in migrations:
            if name not in existing_columns:
                connection.execute(f"ALTER TABLE audit_logs ADD COLUMN {name} {sql_type}")
        if "entity_type" not in existing_columns and "entity" in existing_columns:
            connection.execute("ALTER TABLE audit_logs ADD COLUMN entity_type TEXT")
            connection.execute("UPDATE audit_logs SET entity_type = entity WHERE entity_type IS NULL")
        if "user_id" not in existing_columns and "actor_id" in existing_columns:
            connection.execute("ALTER TABLE audit_logs ADD COLUMN user_id INTEGER")
            connection.execute("UPDATE audit_logs SET user_id = actor_id WHERE user_id IS NULL")
        if "username" not in existing_columns and "actor_username" in existing_columns:
            connection.execute("ALTER TABLE audit_logs ADD COLUMN username TEXT")
            connection.execute("UPDATE audit_logs SET username = actor_username WHERE username IS NULL")
        if "role" not in existing_columns and "actor_username" in existing_columns:
            connection.execute("ALTER TABLE audit_logs ADD COLUMN role TEXT")
        if "old_value" not in existing_columns and "old_role" in existing_columns:
            connection.execute("ALTER TABLE audit_logs ADD COLUMN old_value TEXT")
            connection.execute("UPDATE audit_logs SET old_value = old_role WHERE old_value IS NULL")
        if "new_value" not in existing_columns and "new_role" in existing_columns:
            connection.execute("ALTER TABLE audit_logs ADD COLUMN new_value TEXT")
            connection.execute("UPDATE audit_logs SET new_value = new_role WHERE new_value IS NULL")
        if "details" not in existing_columns:
            connection.execute("ALTER TABLE audit_logs ADD COLUMN details TEXT")
        if "ip_address" not in existing_columns:
            connection.execute("ALTER TABLE audit_logs ADD COLUMN ip_address TEXT")
        if "user_agent" not in existing_columns:
            connection.execute("ALTER TABLE audit_logs ADD COLUMN user_agent TEXT")
        if "request_url" not in existing_columns:
            connection.execute("ALTER TABLE audit_logs ADD COLUMN request_url TEXT")

    def _ensure_cms_tables(connection):
        connection.execute(
            '''
            CREATE TABLE IF NOT EXISTS cms_pages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                page_key TEXT NOT NULL UNIQUE,
                endpoint TEXT NOT NULL,
                rule TEXT NOT NULL,
                title TEXT NOT NULL,
                group_name TEXT DEFAULT 'Storefront',
                preview_url TEXT DEFAULT '',
                is_dynamic INTEGER NOT NULL DEFAULT 0,
                is_protected INTEGER NOT NULL DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            '''
        )
        connection.execute(
            '''
            CREATE TABLE IF NOT EXISTS cms_page_versions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                page_key TEXT NOT NULL,
                version_number INTEGER NOT NULL DEFAULT 1,
                status TEXT NOT NULL DEFAULT 'draft',
                title TEXT NOT NULL,
                data TEXT NOT NULL DEFAULT '{"elements":[],"sections":[]}',
                seo_title TEXT DEFAULT '',
                meta_description TEXT DEFAULT '',
                meta_keywords TEXT DEFAULT '',
                og_image TEXT DEFAULT '',
                canonical_url TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                created_by INTEGER,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                published_at TEXT,
                FOREIGN KEY (page_key) REFERENCES cms_pages(page_key) ON DELETE CASCADE,
                FOREIGN KEY (created_by) REFERENCES users(id) ON DELETE SET NULL
            )
            '''
        )
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_cms_page_versions_lookup ON cms_page_versions(page_key, status, id DESC)"
        )

    def _ensure_website_builder_tables(connection):
        connection.execute(
            '''
            CREATE TABLE IF NOT EXISTS website_builder_pages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                page_key TEXT NOT NULL UNIQUE,
                endpoint TEXT NOT NULL,
                route_rule TEXT NOT NULL,
                title TEXT NOT NULL,
                group_name TEXT DEFAULT 'Storefront',
                preview_url TEXT DEFAULT '',
                page_kind TEXT DEFAULT 'static',
                is_system INTEGER NOT NULL DEFAULT 0,
                is_protected INTEGER NOT NULL DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            '''
        )
        connection.execute(
            '''
            CREATE TABLE IF NOT EXISTS website_builder_page_versions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                page_id INTEGER NOT NULL,
                version_number INTEGER NOT NULL DEFAULT 1,
                status TEXT NOT NULL DEFAULT 'draft',
                schema_json TEXT NOT NULL DEFAULT '{"sections":[]}',
                notes TEXT DEFAULT '',
                created_by INTEGER,
                base_version_id INTEGER,
                published_at TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(page_id) REFERENCES website_builder_pages(id) ON DELETE CASCADE,
                FOREIGN KEY(created_by) REFERENCES users(id) ON DELETE SET NULL,
                FOREIGN KEY(base_version_id) REFERENCES website_builder_page_versions(id) ON DELETE SET NULL,
                UNIQUE(page_id, version_number)
            )
            '''
        )
        connection.execute(
            '''
            CREATE TABLE IF NOT EXISTS website_builder_component_defs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                component_key TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                icon TEXT DEFAULT 'bi-square',
                description TEXT DEFAULT '',
                schema_json TEXT NOT NULL DEFAULT '[]',
                default_props_json TEXT NOT NULL DEFAULT '{}',
                supports_children INTEGER NOT NULL DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            '''
        )
        connection.execute(
            '''
            CREATE TABLE IF NOT EXISTS website_builder_section_templates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                template_key TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT DEFAULT '',
                preview_label TEXT DEFAULT '',
                schema_json TEXT NOT NULL DEFAULT '{}',
                is_system INTEGER NOT NULL DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            '''
        )
        connection.execute(
            '''
            CREATE TABLE IF NOT EXISTS website_builder_publications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                page_id INTEGER NOT NULL,
                version_id INTEGER NOT NULL,
                published_by INTEGER,
                rollback_from_version_id INTEGER,
                notes TEXT DEFAULT '',
                published_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(page_id) REFERENCES website_builder_pages(id) ON DELETE CASCADE,
                FOREIGN KEY(version_id) REFERENCES website_builder_page_versions(id) ON DELETE CASCADE,
                FOREIGN KEY(published_by) REFERENCES users(id) ON DELETE SET NULL,
                FOREIGN KEY(rollback_from_version_id) REFERENCES website_builder_page_versions(id) ON DELETE SET NULL
            )
            '''
        )
        connection.execute(
            '''
            CREATE TABLE IF NOT EXISTS website_builder_media_assets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                asset_key TEXT NOT NULL UNIQUE,
                name TEXT NOT NULL,
                file_name TEXT NOT NULL,
                file_path TEXT NOT NULL,
                file_type TEXT NOT NULL,
                mime_type TEXT DEFAULT '',
                size_bytes INTEGER NOT NULL DEFAULT 0,
                width INTEGER,
                height INTEGER,
                duration_seconds REAL,
                alt_text TEXT DEFAULT '',
                folder TEXT DEFAULT 'library',
                tags_json TEXT NOT NULL DEFAULT '[]',
                metadata_json TEXT NOT NULL DEFAULT '{}',
                uploaded_by INTEGER,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(uploaded_by) REFERENCES users(id) ON DELETE SET NULL
            )
            '''
        )
        connection.execute("CREATE INDEX IF NOT EXISTS idx_builder_pages_group ON website_builder_pages(group_name, title)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_builder_versions_page_status ON website_builder_page_versions(page_id, status, version_number DESC)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_builder_components_category ON website_builder_component_defs(category, name)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_builder_publications_page ON website_builder_publications(page_id, published_at DESC)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_builder_media_folder ON website_builder_media_assets(folder, created_at DESC)")

    def _seed_products_if_empty(connection):
        count = connection.execute("SELECT COUNT(*) AS count FROM products").fetchone()[0]
        if count > 0:
            return
        # Use seed slugs that are unlikely to conflict with test fixtures.
        seed_rows = [
            ("seed-aurora-tote", "Aurora Tote", "sacs", None, 129, 149, "bag-1.jpg", "Sac cabas en cuir grainé, finitions dorées. Pièce signature de la maison.", 25),
            ("seed-eclat-shoulder", "Éclat Shoulder", "sacs", None, 149, 179, "bag-2.jpg", "Sac porté épaule, cuir lisse et chaîne dorée.", 25),
            ("seed-nuit-clutch", "Nuit Clutch", "sacs", None, 89, 99, "bag-3.jpg", "Pochette de soirée en cuir verni noir.", 25),
        ]
        connection.executemany(
            "INSERT INTO products(slug,name,category,category_id,price_eur,old_price_eur,image,description,stock) VALUES (?,?,?,?,?,?,?,?,?)",
            seed_rows,
        )

    con.executescript('''
    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE NOT NULL,
        username TEXT UNIQUE COLLATE NOCASE,
        password_hash TEXT NOT NULL,
        full_name TEXT,
        phone TEXT,
        role TEXT DEFAULT 'customer',
        is_admin INTEGER DEFAULT 0,
        is_active INTEGER DEFAULT 1,
        password_reset_token TEXT,
        password_reset_sent_at TEXT,
        is_verified INTEGER DEFAULT 0,
        last_login TEXT,
        country TEXT,
        address TEXT,
        city TEXT,
        postal_code TEXT,
        email_orders INTEGER DEFAULT 1,
        email_promo INTEGER DEFAULT 1,
        newsletter INTEGER DEFAULT 1,
        sms_notifications INTEGER DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        slug TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        category TEXT NOT NULL,
        category_id INTEGER,
        price_eur INTEGER NOT NULL,
        old_price_eur INTEGER DEFAULT 0,
        image TEXT NOT NULL,
        description TEXT,
        stock INTEGER DEFAULT 25,
        FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL
    );
    CREATE TABLE IF NOT EXISTS favorites (
        user_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        PRIMARY KEY (user_id, product_id),
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
        FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        full_name TEXT, phone TEXT, email TEXT, address TEXT, city TEXT, zip TEXT, country TEXT,
        total_eur INTEGER NOT NULL,
        shipping_fee_eur INTEGER NOT NULL DEFAULT 0,
        payment_method TEXT DEFAULT 'Carte',
        payment_status TEXT DEFAULT 'pending',
        status TEXT DEFAULT 'pending',
        tracking_number TEXT,
        estimated_delivery TEXT,
        last_status_update TEXT,
        status_updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        product_name TEXT NOT NULL,
        unit_price_eur INTEGER NOT NULL,
        quantity INTEGER NOT NULL,
        FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS product_colors (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL,
        name TEXT NOT NULL DEFAULT 'Standard',
        sku TEXT,
        price_eur INTEGER,
        old_price_eur INTEGER,
        stock INTEGER NOT NULL DEFAULT 0,
        is_default INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
        UNIQUE(product_id, name)
    );
    CREATE TABLE IF NOT EXISTS product_images (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL,
        image_path TEXT NOT NULL,
        sort_order INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS product_color_images (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_color_id INTEGER NOT NULL,
        image_path TEXT NOT NULL,
        sort_order INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY (product_color_id) REFERENCES product_colors(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS product_variants (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL,
        color_id INTEGER,
        size TEXT,
        sku TEXT,
        price_eur INTEGER,
        old_price_eur INTEGER,
        stock INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
        FOREIGN KEY (color_id) REFERENCES product_colors(id) ON DELETE SET NULL
    );
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT, email TEXT, message TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS newsletter_subscribers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE NOT NULL,
        subscribed_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS about_page (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT DEFAULT 'La Maison',
        subtitle TEXT DEFAULT 'L''art de l''or et de l''élégance',
        summary TEXT DEFAULT 'GOLD Aura est une marque de luxe, dédiée à la beauté et à l''élégance. Nous proposons une sélection haut de gamme de produits de parfumerie et cosmétiques enrichis en ingrédients nobles.',
        alternate_summary TEXT DEFAULT 'Une maison où chaque détail brille et chaque parfum raconte une histoire.',
        image_url TEXT DEFAULT '',
        video_url TEXT DEFAULT '',
        media_type TEXT DEFAULT 'image',
        media_file TEXT DEFAULT '',
        highlighted_value TEXT DEFAULT 'Luxe, audace et raffinement',
        values_list TEXT DEFAULT 'Artisanat|Dorure|Exclusivité|Émotion',
        font_family TEXT DEFAULT 'Playfair Display',
        title_size INTEGER DEFAULT 48,
        subtitle_size INTEGER DEFAULT 28,
        summary_size INTEGER DEFAULT 18,
        paragraph_size INTEGER DEFAULT 18,
        value_size INTEGER DEFAULT 16,
        title_color TEXT DEFAULT '#111111',
        subtitle_color TEXT DEFAULT '#4a4a4a',
        text_color TEXT DEFAULT '#333333',
        background_color TEXT DEFAULT '#ffffff',
        value_color TEXT DEFAULT '#d4af37',
        alignment TEXT DEFAULT 'left',
        max_width INTEGER DEFAULT 800,
        spacing INTEGER DEFAULT 24,
        paragraph_spacing INTEGER DEFAULT 18,
        animation TEXT DEFAULT 'fade',
        animation_duration REAL DEFAULT 0.8,
        text_align TEXT DEFAULT 'left'
    );
    CREATE TABLE IF NOT EXISTS about_paragraphs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        about_page_id INTEGER NOT NULL,
        title TEXT DEFAULT '',
        content TEXT NOT NULL,
        image_url TEXT DEFAULT '',
        sort_order INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY (about_page_id) REFERENCES about_page(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS about_values (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        about_page_id INTEGER NOT NULL,
        icon TEXT DEFAULT 'bi-star-fill',
        title TEXT NOT NULL,
        description TEXT NOT NULL,
        sort_order INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY (about_page_id) REFERENCES about_page(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS about_cards (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        about_page_id INTEGER NOT NULL,
        icon TEXT DEFAULT 'bi-star-fill',
        title TEXT NOT NULL,
        description TEXT NOT NULL,
        image_url TEXT DEFAULT '',
        sort_order INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY (about_page_id) REFERENCES about_page(id) ON DELETE CASCADE
    );
    CREATE TABLE IF NOT EXISTS home_hero (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        eyebrow TEXT DEFAULT 'Collection 2026',
        headline TEXT DEFAULT 'GOLD Aura — L''Élégance dorée',
        highlight TEXT DEFAULT 'Brillance et audace',
        subheadline TEXT DEFAULT 'Découvrez nos créations de parfumerie et cosmétiques de prestige.',
        button_text TEXT DEFAULT 'Découvrir',
        button_url TEXT DEFAULT '/boutique',
        background_url TEXT DEFAULT '',
        background_video_url TEXT DEFAULT '',
        text_position TEXT DEFAULT 'center',
        overlay_opacity INTEGER DEFAULT 30,
        text_color TEXT DEFAULT '#ffffff',
        button_color TEXT DEFAULT '#d4af37',
        animation TEXT DEFAULT 'fade',
        text_transform TEXT DEFAULT 'none'
    );
    CREATE TABLE IF NOT EXISTS settings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        shop_name TEXT DEFAULT '',
        shop_logo TEXT DEFAULT '',
        shop_favicon TEXT DEFAULT '',
        shop_email TEXT DEFAULT '',
        shop_phone TEXT DEFAULT '',
        shop_whatsapp TEXT DEFAULT '',
        shop_address TEXT DEFAULT '',
        shop_currency TEXT DEFAULT 'DH',
        shop_timezone TEXT DEFAULT 'Africa/Casablanca',
        shop_language TEXT DEFAULT 'fr',
        theme_primary TEXT DEFAULT '#d4af37',
        theme_secondary TEXT DEFAULT '#111111',
        theme_admin TEXT DEFAULT 'clair',
        login_background TEXT DEFAULT '',
        admin_logo TEXT DEFAULT '',
        checkout_guest INTEGER NOT NULL DEFAULT 1,
        checkout_require_account INTEGER NOT NULL DEFAULT 0,
        checkout_cash_on_delivery INTEGER NOT NULL DEFAULT 1,
        checkout_bank_transfer INTEGER NOT NULL DEFAULT 1,
        checkout_min_amount INTEGER NOT NULL DEFAULT 0,
        shipping_threshold_eur INTEGER NOT NULL DEFAULT 500,
        shipping_fee_eur INTEGER NOT NULL DEFAULT 15,
        shipping_city_pricing INTEGER NOT NULL DEFAULT 1,
        shipping_unknown_city_fee INTEGER NOT NULL DEFAULT 15,
        shipping_delay TEXT DEFAULT '2 à 4 jours',
        security_password TEXT DEFAULT '',
        security_username TEXT DEFAULT '',
        security_2fa INTEGER NOT NULL DEFAULT 0,
        security_session_timeout INTEGER NOT NULL DEFAULT 60,
        smtp_shop_email TEXT DEFAULT 'contact@goldaura.com',
        smtp_host TEXT DEFAULT '',
        smtp_port INTEGER NOT NULL DEFAULT 587,
        smtp_username TEXT DEFAULT '',
        smtp_password TEXT DEFAULT '',
        smtp_sender TEXT DEFAULT 'GOLD Aura',
        instagram_url TEXT DEFAULT '',
        maintenance_mode_enabled INTEGER NOT NULL DEFAULT 0,
        maintenance_message TEXT DEFAULT '',
        maintenance_end_at TEXT DEFAULT '',
        notification_new_order INTEGER NOT NULL DEFAULT 1,
        notification_cancelled_order INTEGER NOT NULL DEFAULT 0,
        notification_low_stock INTEGER NOT NULL DEFAULT 0,
        notification_new_customer INTEGER NOT NULL DEFAULT 0,
        notification_login_failure INTEGER NOT NULL DEFAULT 0,
        notification_system_errors INTEGER NOT NULL DEFAULT 0,
        notification_security_alerts INTEGER NOT NULL DEFAULT 0,
        product_default_stock INTEGER NOT NULL DEFAULT 25,
        product_stock_management INTEGER NOT NULL DEFAULT 1,
        product_out_of_stock INTEGER NOT NULL DEFAULT 0,
        product_default_image TEXT DEFAULT ''
    );
    CREATE TABLE IF NOT EXISTS shipping_cities (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        city TEXT NOT NULL,
        fee_eur INTEGER NOT NULL DEFAULT 0,
        postal_codes TEXT DEFAULT '',
        shipping_delay TEXT DEFAULT '2 à 4 jours'
    );
    CREATE TABLE IF NOT EXISTS shipping_prices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        city TEXT NOT NULL UNIQUE,
        price INTEGER NOT NULL DEFAULT 0,
        delivery_days TEXT DEFAULT '',
        active INTEGER NOT NULL DEFAULT 1
    );
    CREATE TABLE IF NOT EXISTS settings_drafts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        data TEXT NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        saved_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS product_drafts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL,
        data TEXT NOT NULL,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
        saved_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS shipping_drafts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        shipping_city_id INTEGER,
        city TEXT,
        fee_eur INTEGER NOT NULL DEFAULT 0,
        deleted INTEGER NOT NULL DEFAULT 0,
        saved_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS shipping_postal_codes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        shipping_city_id INTEGER,
        postal_code TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS shipping_postal_code_drafts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        shipping_postal_code_id INTEGER,
        shipping_city_id INTEGER,
        postal_code TEXT,
        deleted INTEGER NOT NULL DEFAULT 0,
        saved_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS homepage_sections (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        slug TEXT UNIQUE NOT NULL,
        title TEXT NOT NULL,
        subtitle TEXT DEFAULT '',
        category_id INTEGER,
        sort_order INTEGER DEFAULT 0,
        max_products INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY (category_id) REFERENCES categories(id)
    );
    CREATE TABLE IF NOT EXISTS homepage_section_products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        section_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        position INTEGER NOT NULL DEFAULT 0,
        FOREIGN KEY (section_id) REFERENCES homepage_sections(id) ON DELETE CASCADE,
        FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
        UNIQUE(section_id, product_id)
    );
    CREATE UNIQUE INDEX IF NOT EXISTS idx_homepage_section_products_section_product ON homepage_section_products(section_id, product_id);
    ''')
    _ensure_user_columns(con)
    _ensure_settings_columns(con)
    _ensure_order_tracking_columns(con)
    _ensure_homepage_section_columns(con)
    _ensure_product_variant_tables(con)
    _ensure_order_status_history_table(con)
    _ensure_audit_logs_columns(con)
    _ensure_cms_tables(con)
    _ensure_website_builder_tables(con)
    _migrate_product_media(con)
    _seed_products_if_empty(con)
    # Seed default shipping_prices for common Moroccan cities if table empty
    count = con.execute('SELECT COUNT(*) AS c FROM shipping_prices').fetchone()[0]
    if count == 0:
        seed = [
            ('Casablanca', 40, '1-2 jours', 1),
            ('Rabat', 35, '1-2 jours', 1),
            ('Marrakech', 55, '2-3 jours', 1),
            ('Tanger', 60, '2-3 jours', 1),
            ('Fès', 50, '2-3 jours', 1),
            ('Agadir', 70, '2-4 jours', 1),
            ('Meknès', 50, '2-3 jours', 1),
            ('Oujda', 80, '3-5 jours', 1),
        ]
        con.executemany('INSERT OR IGNORE INTO shipping_prices(city,price,delivery_days,active) VALUES (?,?,?,?)', seed)
        con.commit()
    try:
        from services.website_builder_service import sync_builder_foundation
        sync_builder_foundation(con)
    except Exception:
        pass
    con.commit()
    _seed_default_admin(con)
    con.close()
    with _DB_INIT_LOCK:
        _INITIALIZED_DB_PATHS.add(db_path)


def _seed_default_admin(con):
    default_email = "admin@goldaura.ma"
    default_username = "goldaura"
    row = con.execute("SELECT id FROM users WHERE username=? COLLATE NOCASE", (default_username,)).fetchone()
    if row is not None:
        con.execute(
            "UPDATE users SET role=?, is_admin=?, is_active=1, is_verified=1 WHERE username=? COLLATE NOCASE",
            ("super_ceo", 1, default_username),
        )
    else:
        default_password = generate_password_hash("230207")
        con.execute(
            "INSERT OR IGNORE INTO users(email, username, password_hash, full_name, role, is_admin, is_active, is_verified) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (default_email, default_username, default_password, "Gold Aura Admin", "super_ceo", 1, 1, 1),
        )
    con.execute(
        "UPDATE users SET role=?, is_admin=? WHERE role=? AND LOWER(username) != ?",
        ("ceo", 1, "super_ceo", default_username.lower()),
    )
    con.commit()
