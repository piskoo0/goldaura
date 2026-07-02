SCHEMA_SQL = '''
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
    last_login TEXT,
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
    shipping_unknown_city_fee INTEGER NOT NULL DEFAULT 15
);
CREATE TABLE IF NOT EXISTS shipping_cities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    city TEXT NOT NULL,
    fee_eur INTEGER NOT NULL DEFAULT 0,
    postal_codes TEXT DEFAULT ''
);
CREATE TABLE IF NOT EXISTS settings_drafts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    data TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS product_drafts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL,
    data TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS shipping_drafts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    city_id INTEGER NOT NULL,
    data TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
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
CREATE TABLE IF NOT EXISTS audit_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    username TEXT,
    role TEXT,
    action TEXT NOT NULL,
    entity_type TEXT,
    entity_id TEXT,
    old_value TEXT,
    new_value TEXT,
    ip_address TEXT,
    user_agent TEXT,
    request_url TEXT,
    severity TEXT DEFAULT 'info',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
'''
