-- 002_create_shipping_prices.sql
-- Create shipping_prices table
CREATE TABLE IF NOT EXISTS shipping_prices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    city TEXT NOT NULL UNIQUE,
    price INTEGER NOT NULL DEFAULT 0,
    delivery_days TEXT DEFAULT '',
    active INTEGER NOT NULL DEFAULT 1
);
