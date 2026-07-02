-- 001_add_phone.sql
-- Add phone column to users table if missing
ALTER TABLE users ADD COLUMN phone TEXT;
