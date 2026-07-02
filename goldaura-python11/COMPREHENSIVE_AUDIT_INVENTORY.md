# GoldAura Flask E-Commerce - Comprehensive Audit Inventory

**Date**: 2026-06-27  
**Project**: GoldAura (Gold Aura) - Luxury e-commerce platform  
**Language**: Python/Flask, HTML, CSS, JavaScript  
**Database**: SQLite  
**Status**: Exploratory Phase (Read-Only Analysis)

---

## Executive Summary

GoldAura is a monolithic Flask-based e-commerce application with **8,852 lines of Python code** distributed across **52 Python files**. The application serves as a luxury goods marketplace with comprehensive admin capabilities, user management, order processing, and shipping coordination.

### Key Metrics

| Metric | Count |
|--------|-------|
| **Total Python LOC** | 8,852 |
| **Python Files** | 52 |
| **HTML Templates** | 36 |
| **CSS Files** | 4 |
| **JavaScript Files** | 10 |
| **Database Tables** | 18 |
| **Blueprints** | 4 (admin, auth, main, shop) |
| **Routes (Total)** | 67 |
| **Service Modules** | 8 |
| **Model Modules** | 8 |
| **Test Files** | 8 |

---

## 1. APPLICATION ENTRY POINT

### File: [app.py](app.py)
- **Lines of Code**: 3,139
- **Purpose**: Main Flask application, middleware, decorators, global helpers
- **Dependencies**: Flask, Werkzeug, itsdangerous, database.db, extensions, config, services, models, utils

#### Key Responsibilities:
1. Flask app initialization and configuration
2. Blueprint registration (admin, auth, main, shop)
3. Role-based access control decorators
4. Global middleware (maintenance mode enforcement)
5. Context processors (inject globals to templates)
6. Utility functions (shipping, payment normalization, CSV export)
7. Legacy route aliases for backward compatibility

#### Key Classes/Constants:
- **Role Constants**: `ROLE_CUSTOMER`, `ROLE_ADMINISTRATOR`, `ROLE_CEO`, `ROLE_SUPER_CEO`
- **Status Options**: payment statuses, order statuses
- **Role Hierarchy**: 4-tier hierarchy system
- **Decorators**:
  - `@login_required` - Basic authentication
  - `@admin_required` - Admin-level access
  - `@ceo_required` - CEO-level access
  - `@super_ceo_required` - Super CEO access (highest level)
  - `@role_required(*allowed_roles)` - Flexible role checking

#### Key Functions (50+):
- `current_user()` - Get current user from session
- `authenticate_user(username, password)` - Authentication logic
- `is_admin_user(user)`, `is_ceo(user)`, `is_super_ceo(user)` - Role checkers
- `can_manage_user(actor, target_user)` - Authorization
- `normalize_payment_method_value()` - Payment normalization
- `get_settings()` - Configuration management
- `cart_items_and_total()` - Cart calculation
- `get_effective_shipping_fee()` - Shipping calculation
- `build_series()` - Analytics data aggregation

#### Potential Issues/Observations:
1. **Monolithic size**: 3,139 lines is very large for a single file
2. **Multiple responsibilities**: App initialization, middleware, utils, and business logic mixed
3. **Code duplication**: Some functions duplicated from admin_helpers.py
4. **Circular imports possible**: Services import app functions which import services
5. **Legacy code**: Comments about deprecated routes suggest ongoing refactoring

---

## 2. BLUEPRINTS & ROUTES

### Blueprint Structure Overview

```
blueprints/
├── admin/
│   ├── __init__.py (2 LOC)
│   └── routes.py (2,532 LOC, 43 routes)
├── auth/
│   ├── __init__.py (3 LOC)
│   └── routes.py (218 LOC, 7 routes)
├── main/
│   ├── __init__.py (3 LOC)
│   └── routes.py (82 LOC, 10 routes)
├── shop/
│   ├── __init__.py (3 LOC)
│   └── routes.py (184 LOC, 7 routes)
└── __init__.py (1 LOC)
```

**Total Blueprint Routes**: 67 endpoints

---

### 2.1 ADMIN BLUEPRINT
**File**: [blueprints/admin/routes.py](blueprints/admin/routes.py)  
**Lines of Code**: 2,532  
**Routes**: 43  
**Access Control**: @admin_required decorator

#### Routes (43 Total):

##### Dashboard & Overview (3)
1. `GET/POST /admin` → `admin()` - Admin products listing (default admin view)
2. `GET /admin/products` → `admin_products()` - Admin product management
3. `GET /admin/dashboard` → `admin_dashboard()` - Analytics dashboard

##### Homepage Management (9)
4. `GET /admin/homepage` → `admin_homepage()` - Homepage management
5. `GET/POST /admin/about` → `admin_about()` - About page editing
6. `GET/POST /admin/home/hero` → `admin_home_hero()` - Hero section editing
7. `GET/POST /admin/homepage/section/new` → `admin_homepage_section_new()` - Create section
8. `GET/POST /admin/homepage/section/<int:section_id>/edit` → `admin_homepage_section_edit()` - Edit section
9. `POST /admin/homepage/section/<int:section_id>/delete` → `admin_homepage_section_delete()` - Delete section
10. `POST /admin/homepage/action` → `admin_homepage_action()` - Dynamic section actions
11. `GET /admin/statistics` → `admin_statistics()` - Statistics view

##### User Management (11)
12. `GET/POST /admin/users` → `admin_users()` - User listing & bulk operations
13. `POST /admin/users/add` → `admin_users_add()` - Create new user
14. `POST /admin/users/<int:uid>/edit` → `admin_users_edit()` - Edit generic user
15. `POST /admin/users/administrator/add` → `admin_users_administrator_add()` - Add admin
16. `POST /admin/users/administrator/<int:uid>/edit` → `admin_users_administrator_edit()` - Edit admin
17. `POST /admin/users/client/add` → `admin_users_client_add()` - Add customer
18. `POST /admin/users/client/<int:uid>/edit` → `admin_users_client_edit()` - Edit customer
19. `POST /admin/users/<int:uid>/toggle-admin` → `admin_users_toggle_admin()` - Toggle admin flag
20. `POST /admin/users/<int:uid>/toggle-status` → `admin_users_toggle_status()` - Activate/deactivate user
21. `POST /admin/users/<int:uid>/delete` → `admin_users_delete()` - Delete user
22. `GET /history` → `history()` - Order history/audit log

##### Product Management (9)
23. `POST /admin/stock/<int:pid>` → `admin_stock()` - Update product stock
24. `POST /admin/prices` → `admin_prices()` - Bulk price updates
25. `POST /admin/price/<int:pid>` → `admin_price()` - Single product price update
26. `POST /admin/product/<int:pid>/draft/save` → `admin_product_draft_save()` - Save product draft
27. `POST /admin/product/<int:pid>/draft/discard` → `admin_product_draft_discard()` - Discard draft
28. `GET/POST /admin/product/add` → `admin_product_add()` - Add new product
29. `GET/POST /admin/product/<int:pid>/edit` → `admin_product_edit()` - Edit product
30. `POST /admin/product/<int:pid>/delete` → `admin_product_delete()` - Delete product

##### Order Management (5)
31. `GET /admin/orders/<int:oid>` → `admin_order_view()` - View order details
32. `GET/POST /admin/orders/<int:oid>/status` → `admin_order_status()` - Update order status
33. `GET /admin/orders/<int:oid>/invoice` → `admin_order_invoice()` - Generate invoice PDF
34. `POST /admin/orders/<int:oid>/delete` → `admin_order_delete()` - Delete order

##### Settings & Configuration (6)
35. `GET/POST /admin/settings` → `admin_settings()` - Site settings configuration
36. `GET/POST /admin/categories` → `admin_categories()` - Category management
37. `GET /admin/shipping` → `admin_shipping()` - Shipping configuration
38. `POST /admin/shipping/draft/save` → `admin_shipping_draft_save()` - Save shipping draft
39. `POST /admin/shipping/publish` → `admin_shipping_publish()` - Publish shipping config
40. `POST /admin/shipping/draft/discard` → `admin_shipping_draft_discard()` - Discard shipping draft
41. `POST /admin/shipping/city/add` → `admin_shipping_city_add()` - Add shipping city
42. `POST /admin/shipping/city/<int:cid>/update` → `admin_shipping_city_update()` - Update city
43. `POST /admin/shipping/city/<int:cid>/delete` → `admin_shipping_city_delete()` - Delete city

#### Key Functions in Admin Routes:
- User management with role-based creation/editing
- Product CRUD with draft/version control
- Order status workflow management
- Shipping city/postal code configuration
- Homepage section dynamic editing
- CSV export capabilities (products, customers, orders)
- Analytics and reporting

#### Dependencies:
- Services: admin_helpers, email_service, upload_service, product_service, shop_service
- Models: Core database operations
- Utils: CSV building, uploads, normalization

#### Potential Issues/Observations:
1. **Extremely large file**: 2,532 LOC in single routes file is unmaintainable
2. **Inconsistent decorators**: Mix of @admin_required and explicit role checks
3. **Many related functions**: Should be split into sub-blueprints or modules
4. **Code duplication**: Validation logic repeated across multiple endpoints
5. **Missing error handling**: Limited try-catch blocks for database operations
6. **No input validation framework**: Manual validation scattered throughout

---

### 2.2 AUTH BLUEPRINT
**File**: [blueprints/auth/routes.py](blueprints/auth/routes.py)  
**Lines of Code**: 218  
**Routes**: 7  
**Access Control**: None (public endpoints) + @login_required for logout

#### Routes (7 Total):
1. `GET/POST /login` → `login()` - User login with comprehensive auth flow
2. `GET/POST /forgot-password` → `forgot_password()` - Password reset request
3. `GET/POST /reset-password/<token>` → `reset_password()` - Token-based password reset
4. `GET/POST /register` → `register()` - User registration with validation
5. `POST /resend-verification` → `resend_verification()` - Resend verification email
6. `GET /verify-email/<token>` → `verify_email()` - Email verification
7. `GET /logout` → `logout()` - Session logout

#### Key Functions:
- `authenticate_user()` - Returns structured auth result with status/message
- `validate_password()` - 12+ char, uppercase, lowercase, digit, special char requirements
- `is_disposable_email()` - Security check against temporary email services
- `is_password_compromised()` - Calls haveibeenpwned API (5-second timeout)
- Email verification token generation and validation

#### Dependencies:
- Services: auth_service, email_service
- Models: user models
- Utilities: URLSafeTimedSerializer, password hashing

#### Potential Issues/Observations:
1. **Security**: External API call to haveibeenpwned could leak password info
2. **Email dependency**: Auth flow requires working SMTP configuration
3. **Disposable email list**: Hardcoded list (missing many modern services)
4. **Password requirements**: 12 character minimum may be too strict for some users
5. **Token expiration**: 1-hour password reset token lifetime (could be documented)

---

### 2.3 MAIN BLUEPRINT
**File**: [blueprints/main/routes.py](blueprints/main/routes.py)  
**Lines of Code**: 82  
**Routes**: 10  
**Access Control**: Mixed (@login_required for account features)

#### Routes (10 Total):
1. `GET /` → `index()` - Homepage with sections & hero
2. `POST /newsletter/subscribe` → `newsletter_subscribe()` - Newsletter signup
3. `GET /a-propos` → `about()` - About page
4. `GET/POST /contact` → `contact()` - Contact form
5. `GET /compte` → `account()` - User account dashboard (login required)
6. `GET /account/orders` → `account_orders()` - User orders list (login required)
7. `GET /account/orders/<int:oid>` → `account_order_detail()` - Order detail view (login required)
8. `GET /account/orders/<int:oid>/tracking` → `account_order_tracking()` - Order tracking (login required)
9. `GET /favoris` → `favorites()` - User favorites list (login required)
10. `POST /favoris/toggle/<int:pid>` → `fav_toggle()` - Toggle product favorite (login required)

#### Key Functions:
- Homepage assembly (sections + hero)
- Contact message creation
- User account & order history display
- Favorites management

#### Dependencies:
- Services: home_service, product_service, shop_service
- Models: user, orders, favorites

#### Potential Issues/Observations:
1. **Minimal validation**: Contact form has no validation
2. **Newsletter signup**: Redirects to registration (behavior unclear)
3. **Simple file**: Limited business logic, mostly data retrieval

---

### 2.4 SHOP BLUEPRINT
**File**: [blueprints/shop/routes.py](blueprints/shop/routes.py)  
**Lines of Code**: 184  
**Routes**: 7  
**Access Control**: Mixed (checkout requires POST validation)

#### Routes (7 Total):
1. `GET /boutique` → `boutique()` - Product catalog/shopping page
2. `GET /api/products` → `api_products()` - Product listing API (JSON)
3. `GET /produit/<slug>` → `product_detail()` - Single product detail page
4. `POST /cart/add/<int:pid>` → `cart_add()` - Add item to cart (session-based)
5. `POST /cart/update/<int:pid>` → `cart_update()` - Update cart quantity
6. `GET /cart` → `cart()` - Cart display page
7. `GET/POST /checkout` → `checkout()` - Order creation & payment flow

#### Key Functions:
- Product filtering (category, search, sorting)
- Cart management (add, update, remove via AJAX/form)
- Checkout form validation
- Order creation with item tracking
- Payment method selection (3 methods: Card, Cash on Delivery, Bank Transfer)

#### Dependencies:
- Services: product_service, shop_service
- Utils: common utility functions

#### Potential Issues/Observations:
1. **Cart storage**: Session-based carts are lost on logout or browser clear
2. **No persistence**: No saved carts for logged-in users
3. **AJAX handling**: Inconsistent between form submissions and AJAX
4. **Quantity limits**: No maximum quantity validation mentioned

---

## 3. DATABASE STRUCTURE

### Database File: [database/schema.py](database/schema.py)
- **Lines of Code**: 208
- **Purpose**: Database table definitions

### Database Configuration: [database/db.py](database/db.py)
- **Lines of Code**: 383
- **Purpose**: Database initialization, connection management, migrations

### 3.1 Database Tables (18 Total)

#### Core Tables

| Table | Purpose | Key Columns | Relationships |
|-------|---------|-------------|----------------|
| **users** | User accounts | id, email, username, password_hash, full_name, phone, role, is_admin, is_active, password_reset_token, last_login | Users ↔ Orders, Favorites, Audit Logs |
| **categories** | Product categories | id, name, created_at | Categories ← Products |
| **products** | Product inventory | id, slug, name, category, category_id, price_eur, old_price_eur, image, description, stock | Products → Categories, Orders, Favorites, Homepage Sections |
| **favorites** | User wishlist | user_id, product_id | Favorites ← Users & Products |
| **orders** | Customer orders | id, user_id, full_name, phone, email, address, city, zip, country, total_eur, shipping_fee_eur, payment_method, payment_status, status | Orders ← Users, Orders → Order Items, Order Status History |
| **order_items** | Order line items | id, order_id, product_id, product_name, unit_price_eur, quantity | Order Items ← Orders & Products |

#### Content Management Tables

| Table | Purpose | Key Columns |
|-------|---------|-------------|
| **about_page** | About page content | title, subtitle, summary, image_url, video_url, media_type, highlighted_value, styling/layout fields |
| **about_paragraphs** | About page sections | title, content, image_url, sort_order |
| **about_values** | About page values/features | icon, title, description, sort_order |
| **home_hero** | Homepage hero section | eyebrow, headline, highlight, subheadline, button_text/url, background_url, video_url, overlay_opacity, styling fields |
| **homepage_sections** | Homepage product sections | slug, title, subtitle, category_id, sort_order, max_products |
| **homepage_section_products** | Section product assignments | section_id, product_id, position |

#### Configuration & Communication Tables

| Table | Purpose | Key Columns |
|-------|---------|-------------|
| **settings** | Site-wide configuration | shop_name, logo, email, phone, theme_colors, checkout_options, security_settings, SMTP_settings, shipping_thresholds |
| **shipping_cities** | Shipping city pricing | city, fee_eur, postal_codes |
| **messages** | Contact form submissions | name, email, message, created_at |
| **newsletter_subscribers** | Newsletter emails | email, subscribed_at |

#### Draft & Versioning Tables

| Table | Purpose |
|-------|---------|
| **product_drafts** | Product edit drafts |
| **shipping_drafts** | Shipping configuration drafts |
| **settings_drafts** | Settings change drafts |

#### Audit & History Tables

| Table | Purpose | Key Columns |
|-------|---------|-------------|
| **order_status_history** | Order status tracking | order_id, old_status, new_status, changed_at, changed_by |
| **audit_logs** | User/admin action logging | actor_id, actor_username, target_id, target_username, old_role, new_role, action, ip_address |

### 3.2 Database Schema Observations

1. **Legacy fields**: `is_admin` INTEGER on users (role-based system also present) - duplicated authorization
2. **Monetary values**: Stored as INTEGER (EUR cents or whole units - unclear)
3. **Timestamps**: TEXT format with ISO format strings (not UNIX timestamps)
4. **No created_at on all tables**: Only some tables have timestamps (orders, users, categories)
5. **Payment methods**: Three hardcoded options stored as TEXT
6. **Postal codes**: Stored as TEXT in shipping_cities (single column, unclear format)
7. **Shipping postal codes table**: Missing from schema.py but referenced in code
8. **order_status_history not in schema**: Referenced in routes but not defined
9. **Audit logs table**: Referenced in code but not in schema
10. **Status values**: Hardcoded in app.py (pending, paid, processing, shipped, delivered, cancelled, refunded)

### 3.3 Foreign Key Relationships
```
users (N) ← orders (1)
orders (1) ← order_items (N) → products (1)
categories (1) ← products (N)
products (1) ← favorites (N) → users (1)
categories (1) ← homepage_sections (N) ← homepage_section_products (N) → products (1)
about_page (1) ← about_paragraphs (N)
about_page (1) ← about_values (N)
```

---

## 4. MODELS (Business Objects)

### Models Directory: [models/](models/)
- **Total Lines**: 264 LOC across 8 files
- **Purpose**: Data access layer / lightweight ORM

### 4.1 Model Files

#### [models/user.py](models/user.py) - 28 LOC
**Functions**:
- `get_user(user_id)` - Fetch user by ID
- `get_user_by_email(email)` - Case-insensitive email lookup
- `get_user_by_username(username)` - Username or email fallback lookup
- `update_user_password_reset(user_id, token_hash, sent_at)` - Store reset token
- `clear_password_reset_token(user_id)` - Clear reset token

**Dependencies**: database.db

**Purpose**: User authentication data access

---

#### [models/product.py](models/product.py) - 50 LOC
**Functions**:
- `get_product(product_id)` - Fetch product by ID
- `get_products(limit, category_id)` - List products with optional filtering
- `create_product(payload)` - Insert new product
- `update_product(product_id, payload)` - Update product fields
- `delete_product(product_id)` - Soft/hard delete

**Payload Fields Supported**:
- slug, name, category, category_id, price_eur, old_price_eur
- image, description, stock

**Dependencies**: database.db

**Purpose**: Product CRUD operations

---

#### [models/order.py](models/order.py) - 50 LOC
**Functions**:
- `build_order_series(db, period)` - Analytics aggregation (year/month/day)
- `get_orders()` - List all orders (newest first)
- `create_order(payload)` - Insert new order record

**Payload Fields Supported**:
- user_id, full_name, phone, email, address, city, zip, country
- total_eur, shipping_fee_eur, payment_method, payment_status, status

**Dependencies**: database.db

**Purpose**: Order data management

---

#### [models/category.py](models/category.py) - 16 LOC
**Functions**:
- `get_categories()` - List all categories with product count
- `create_category(name)` - Create new category

**Dependencies**: database.db

**Purpose**: Category management

---

#### [models/homepage.py](models/homepage.py) - 37 LOC
**Functions**:
- `get_homepage_sections(db)` - Get all sections with products (ordered)
- `get_homepage_section(section_id, db)` - Get single section with products
- `get_section_product_ids(section_id, db)` - Get product IDs for section

**Purpose**: Homepage content assembly

---

#### [models/settings.py](models/settings.py) - 47 LOC
**Functions**:
- `get_settings_row()` - Fetch settings from DB
- `get_shipping_cities()` - List all shipping cities
- `get_shipping_city_by_name(city)` - Case-insensitive city lookup
- `get_shipping_fee(city)` - Get fee for city
- `has_shipping_postal_codes_for_city(city_id)` - Check postal codes configured
- `is_postal_code_valid_for_city(city_id, postal_code)` - Validate postal code

**Purpose**: Settings and shipping configuration access

---

#### [models/contact.py](models/contact.py) - 6 LOC
**Functions**:
- `create_message(name, email, message)` - Save contact form message

**Purpose**: Contact form storage

---

#### [models/favorites.py](models/favorites.py) - 15 LOC
**Functions**:
- `get_favorites(user_id)` - Get user's favorited products
- `toggle_favorite(user_id, product_id)` - Add/remove favorite

**Purpose**: User wishlist management

---

### 4.2 Model Observations

1. **Lightweight ORM**: Not using SQLAlchemy, just raw SQL queries
2. **Limited validation**: Models don't validate data
3. **No transactions**: Models don't manage transaction lifecycle
4. **Direct SQL**: Vulnerable to query logic errors
5. **Inconsistent return types**: Some return cursor.lastrowid, some return booleans
6. **No error handling**: No try-catch in model functions
7. **Pagination missing**: Models don't support pagination

---

## 5. SERVICES (Business Logic Layer)

### Services Directory: [services/](services/)
- **Total Lines**: 970 LOC across 8 files
- **Purpose**: Business logic, complex operations, external integrations

### 5.1 Service Files

#### [services/auth_service.py](services/auth_service.py) - 177 LOC
**Key Functions**:
- `authenticate_user(username, password)` - Comprehensive auth with status returns
- `validate_password(password)` - Strong password validation
- `is_disposable_email(email)` - Temporary email detection
- `is_password_compromised(password)` - HaveIBeenPwned API integration
- `_get_user_value(user, key)` - Safe dict/tuple access helper

**Auth Result Structure**:
```python
{
    'status': 'success|invalid_credentials|not_verified|account_inactive|account_locked',
    'message': 'User-friendly error message',
    'user': user_dict  # Present on success or account_inactive/not_verified
}
```

**Password Requirements**:
- Minimum 12 characters
- At least 1 uppercase letter
- At least 1 lowercase letter
- At least 1 digit
- At least 1 special character

**Disposable Email Domains Blocked**:
- mailinator.com, tempmail.com, 10minutemail.com, guerrillamail.com

**Issues**:
- HaveIBeenPwned API call has 5-second timeout (could block)
- Disposable email list incomplete (hundreds of services not listed)

---

#### [services/email_service.py](services/email_service.py) - 77 LOC
**Key Functions**:
- `get_smtp_settings(get_settings_fn)` - Retrieve SMTP configuration
- `send_password_reset_email(to_email, reset_url, get_settings_fn)` - Send password reset
- `send_smtp_message(cfg, to_email, subject, body, html)` - Generic email sending

**SMTP Configuration Sources** (in order):
1. Database settings table
2. Environment variables: SMTP_HOST, SMTP_USER, SMTP_PASS, MAIL_FROM
3. Fallback: no-reply@goldaura.local

**SMTP Connection Options**:
- SSL connections (port 465)
- STARTTLS connections (default port 587)
- Custom port configuration
- 10-second connection timeout

**Email Format Support**:
- Plain text body (always)
- HTML alternative (optional)

**Issues**:
- No email validation
- No send retry logic
- No rate limiting
- No bounce handling
- No SPF/DKIM configuration guidance

---

#### [services/product_service.py](services/product_service.py) - 20 LOC
**Key Functions**:
- `get_categories(db)` - Wrapper for category model
- `get_homepage_sections(db)` - Wrapper for homepage model
- `get_homepage_section_product_ids(db)` - Build section product mapping
- `get_homepage_section(section_id, db)` - Get single section
- `get_section_product_ids(section_id, db)` - Get product IDs

**Purpose**: Service facade over product/homepage models

---

#### [services/shop_service.py](services/shop_service.py) - 202 LOC
**Key Functions**:
- `create_contact_message(name, email, message)` - Save contact form
- `get_account_orders(user_id)` - User's order history
- `get_favorite_products(user_id)` - User's wishlist
- `toggle_user_favorite(user_id, product_id)` - Add/remove wishlist
- `create_checkout_order(payload)` - Order creation (comprehensive)
- `validate_checkout_form(payload)` - Checkout validation
- `update_order_status(order_id, new_status)` - Status workflow
- `_generate_tracking_number()` - GA + 8 random chars

**Checkout Order Creation** includes:
- Stock deduction (if enabled in settings)
- Low stock notifications (if threshold exceeded)
- Order item creation
- Tracking number generation
- Estimated delivery calculation
- Order confirmation email sending

**Issues**:
- Long functions (create_checkout_order is complex)
- Mixed concerns (order creation + email + notifications)
- No transaction rollback on partial failure
- Stock deduction happens immediately (no hold period)

---

#### [services/upload_service.py](services/upload_service.py) - 29 LOC
**Key Functions**:
- `allowed_image_file(filename)` - Check image extension
- `allowed_file(filename, extensions)` - Generic extension check
- `ensure_dir(path)` - Create directory if not exists
- `ensure_uploads_dir()` - Ensure upload directories exist
- `save_media_upload(upload, upload_type, temp_folder)` - Save uploaded file

**Supported Image Extensions**: jpg, jpeg, png, webp, gif, svg, avif, bmp, ico

**Supported Video Extensions**: mp4, webm, ogv, mov, avi, mkv

**Size Limits**:
- Images: 2 MB
- Media (videos): 20 MB

**Issues**:
- No virus scanning
- No filename sanitization besides secure_filename
- Direct filesystem access
- No CDN integration

---

#### [services/home_service.py](services/home_service.py) - 170 LOC
**Key Functions**:
- `get_about_page(db)` - Retrieve about page with sections & values
- `get_home_hero(db)` - Retrieve homepage hero configuration

**Functionality**:
- Auto-creates default about page if not exists
- Auto-creates default paragraphs if missing
- Auto-creates default values if missing
- Complex styling configuration (colors, fonts, sizes, alignment)
- Multiple media types support (image, video, YouTube)

**Issues**:
- Large function doing data retrieval + initialization + transformation
- Business logic in data access layer
- Default data duplicated in code

---

#### [services/order_service.py](services/order_service.py) - 20 LOC
**Key Functions**:
- `build_order_series(db, period)` - Analytics aggregation by year/month/day

**Purpose**: Minimal service, mostly just wrapper

---

#### [services/admin_helpers.py](services/admin_helpers.py) - 526 LOC
**Purpose**: Helper functions exported from app.py for admin use
**Content**: Duplicates/re-exports from app.py:
- Role checking functions
- Normalization functions
- CSV export helpers
- Database backup/restore
- Media type detection
- Decorator functions

**Issues**:
- Code duplication between app.py and admin_helpers.py
- Should be consolidated into single location
- Circular dependency risk (admin imports from app, app imports from admin)

---

### 5.2 Service Observations

1. **Mixed concerns**: Services do data access, business logic, AND external integrations
2. **No dependency injection**: Hard-coded database calls
3. **No transaction management**: Partial failures can corrupt data
4. **Incomplete error handling**: Many database errors not caught
5. **Long functions**: Some functions exceed 100 lines
6. **Code duplication**: admin_helpers duplicates app.py content
7. **No async/background jobs**: Email sending is synchronous (blocks request)
8. **Weak validation**: Minimal input validation before database operations

---

## 6. UTILITIES & HELPERS

### [utils/common.py](utils/common.py) - 156 LOC
**Key Functions**:
- `slugify(text)` - URL-safe slug generation
- `get_cart()` - Session cart access helper
- `normalize_postal_code(postal_code)` - 5-digit postal code normalization
- `coerce_bool(value, default)` - Type coercion to boolean
- `coerce_int(value, default)` - Type coercion to integer
- `is_valid_url(value)` - URL validation
- `build_csv_response(filename, header, rows)` - CSV generation
- `ensure_dir(path)` - Directory creation
- `safe_upload(upload, allowed_extensions, target_dir, max_size)` - File upload handling
- `import_products_csv(upload)` - CSV product import
- `copy_or_create_category(db, category_name)` - Category lookup/creation

**Issues**:
- Mixed concerns (file I/O, type conversion, CSV, uploads)
- No comprehensive input validation
- URL validation is simplistic
- CSV import could be more robust

---

### [config.py](config.py) - 9 LOC
**Configuration Variables**:
```python
APP_DIR = os.path.dirname(os.path.abspath(__file__))
SECRET_KEY = os.environ.get("SECRET_KEY", "change-me-in-prod")
UPLOADS_DIR = APP_DIR / static / uploads / products
MEDIA_UPLOADS_DIR = APP_DIR / static / uploads / media
ALLOWED_IMAGE_EXTENSIONS = {jpg, jpeg, png, webp, gif, svg, avif, bmp, ico}
ALLOWED_VIDEO_EXTENSIONS = {mp4, webm, ogv, mov, avi, mkv}
MAX_IMAGE_SIZE = 2 MB
MAX_MEDIA_SIZE = 20 MB
```

**Issues**:
- SECRET_KEY default not suitable for production
- No environment-specific configs (dev vs prod)
- Upload directories hardcoded (no flexibility)

---

### [extensions.py](extensions.py) - 4 LOC
**Purpose**: Flask extension initialization
**Content**: Database teardown on app context close

---

## 7. TEMPLATES

### Template Directory: [templates/](templates/)
- **Total Files**: 36 HTML templates

#### Public/Storefront Templates (13)
- `base.html` - Master template (CSS, JS, navigation)
- `index.html` - Homepage
- `about.html` - About page
- `contact.html` - Contact form
- `auth.html` - Login/Register form
- `boutique.html` - Product listing page
- `product.html` - Product detail page
- `cart.html` - Shopping cart
- `checkout.html` - Checkout form
- `account.html` - User account dashboard
- `account_orders.html` - User order list
- `account_order_detail.html` - Order detail view
- `account_order_tracking.html` - Order tracking
- `favorites.html` - User wishlist
- `history.html` - Order history (?)
- `404.html` - Error page
- `maintenance.html` - Maintenance mode

#### Admin Templates (19)
- `admin_base.html` - Admin master template
- `admin.html` - Admin redirect/landing
- `admin_dashboard.html` - Analytics dashboard
- `admin_products.html` - Product management
- `admin_product_add.html` - Product creation
- `admin_product_edit.html` - Product editing
- `admin_categories.html` - Category management
- `admin_homepage.html` - Homepage management
- `admin_homepage_section_form.html` - Section editor
- `admin_home_hero.html` - Hero section editor
- `admin_about.html` - About page editor
- `admin_settings.html` - Site settings
- `admin_users.html` - User management
- `admin_order_view.html` - Order details (admin view)
- `admin_order_status.html` - Order status update
- `admin_order_invoice.html` - Invoice generation
- `admin_shipping.html` - Shipping configuration
- `admin_statistics.html` - Sales analytics

#### Partial/Component Templates (2)
- `_product_card.html` - Reusable product card component
- `_product_card_swiper.html` - Swiper.js product carousel

### Template Observations

1. **Extensive template library**: 36 templates for comprehensive feature set
2. **Separate admin/public**: Clear separation of concerns
3. **Component templates**: Reusable partials exist
4. **No documentation**: No template inheritance diagram
5. **Potential duplication**: Likely shared styles between admin/public versions
6. **Form validation**: Frontend and backend validation split

---

## 8. STATIC ASSETS

### Static Directory: [static/](static/)
- **CSS Files**: 4
- **JavaScript Files**: 10
- **Asset Directories**: css/, js/, img/, uploads/

### CSS Files
1. General stylesheets (presumably in css/ folder)
2. `swiper-homepage.css` - Swiper carousel styling

### JavaScript Files
1. General scripts (presumably in js/ folder)

### Asset Organization
- **Images**: img/ directory
- **Uploads**: uploads/ directory (with subdirs for products/media)

---

## 9. TEST SUITE

### Tests Directory: [tests/](tests/)
- **Total Test Files**: 8
- **Total Test Lines**: 1,074 LOC

### Test Files

| File | LOC | Purpose |
|------|-----|---------|
| [test_auth_flow.py](tests/test_auth_flow.py) | 235 | Authentication workflow |
| [test_auth_security.py](tests/test_auth_security.py) | 197 | Security-focused auth tests |
| [test_admin_users_management.py](tests/test_admin_users_management.py) | 183 | Admin user CRUD operations |
| [test_order_tracking.py](tests/test_order_tracking.py) | 145 | Order status tracking |
| [test_admin_order_view.py](tests/test_admin_order_view.py) | 106 | Admin order viewing |
| [test_homepage_section_editor.py](tests/test_homepage_section_editor.py) | 96 | Homepage section management |
| [test_password_reset_flow.py](tests/test_password_reset_flow.py) | 58 | Password reset workflow |
| [test_admin_blueprint_helpers.py](tests/test_admin_blueprint_helpers.py) | 10 | Helper function tests |

### Test Coverage Observations

1. **Good coverage**: 1,074 LOC tests for 8,852 LOC code ≈ 12% coverage ratio
2. **Focus areas**: Auth, admin operations, order management, homepage
3. **Areas NOT tested**: 
   - Shopping cart operations
   - Checkout process
   - Email service
   - File uploads
   - SMTP configuration
4. **Test framework**: Likely pytest (common in Flask testing)

---

## 10. SUPPORTING FILES

### [database/migrations.py](database/migrations.py) - 4 LOC
- Minimal content, likely placeholder for future migration system
- No active migration management

### [database/db.py](database/db.py) - 383 LOC
**Key Functions**:
- `init_db()` - Create tables from schema
- `get_db()` - Get or create database connection
- `close_db()` - Close database connection

**Responsibilities**:
- SQLite connection pooling
- Row factory configuration (returns dict-like rows)
- Schema initialization
- Connection lifecycle management

### [database/__init__.py](database/__init__.py) - 1 LOC
- Just imports close_db for Flask integration

### [blueprints/__init__.py](blueprints/__init__.py) - 1 LOC
- Just initializes blueprint instances

---

## 11. LEGACY/DEBUG FILES

### Supporting/Debug Scripts

| File | LOC | Purpose |
|------|-----|---------|
| database_legacy.py | 226 | Legacy database handling |
| diagnose_auth.py | 162 | Auth system diagnostics |
| test_auth_fix.py | 47 | Auth fix validation |
| test_settings.py | 239 | Settings validation |
| run_auth_tests.py | 5 | Test runner |
| fix_email.py | 14 | Email fix script |
| fix_verification.py | 14 | Verification fix script |
| inspect_admin.py | 14 | Admin inspection script |

**Observations**:
- Multiple diagnostic/fix scripts suggest ongoing troubleshooting
- Email verification had issues (fix_verification.py)
- Settings configuration had issues (test_settings.py)
- These should be cleaned up in production

---

## 12. COMPREHENSIVE ROUTE INVENTORY

### Complete Route Listing by Endpoint Pattern

#### Authentication Routes (7)
```
POST /login
GET  /login
GET  /logout
GET/POST /forgot-password
GET/POST /reset-password/<token>
GET/POST /register
POST /resend-verification
GET  /verify-email/<token>
```

#### Public/Main Routes (10)
```
GET  /
POST /newsletter/subscribe
GET  /a-propos
GET/POST /contact
GET  /compte
GET  /account/orders
GET  /account/orders/<int:oid>
GET  /account/orders/<int:oid>/tracking
GET  /favoris
POST /favoris/toggle/<int:pid>
```

#### Shopping Routes (7)
```
GET  /boutique
GET  /api/products
GET  /produit/<slug>
POST /cart/add/<int:pid>
POST /cart/update/<int:pid>
GET  /cart
GET/POST /checkout
```

#### Shipping API Routes (2)
```
GET  /shipping/cities/search
GET  /shipping/validate-zip
```

#### Admin Routes (43)
- Dashboard: 3 routes
- Homepage: 9 routes
- Users: 11 routes
- Products: 9 routes
- Orders: 5 routes
- Settings: 6 routes

**Total HTTP Endpoints**: 67+ routes

---

## 13. DEPENDENCIES

### Required Packages (requirements.txt)
```
Flask>=3.0
Werkzeug>=3.0
stripe>=8.0
```

### Python Standard Library (extensively used)
- os, sys, re, csv, io, shutil, tempfile, hashlib, hmac, json
- datetime, timedelta
- functools (wraps decorator)
- urllib.request, urllib.parse (email compromise check)
- smtplib, ssl, email.message (SMTP)
- sqlite3 (database)

### External Dependencies
- **Stripe**: Payment processing (optional, can be skipped)
- **itsdangerous**: Token serialization for password reset
- **Werkzeug**: Security utilities (password hashing, file upload handling)

### Environment Variables Expected
```
SECRET_KEY          - Flask secret key (default: "change-me-in-prod")
STRIPE_PUBLIC_KEY   - Stripe publishable key (optional)
STRIPE_SECRET_KEY   - Stripe secret key (optional)
SMTP_HOST           - Email server host
SMTP_USER           - Email account username
SMTP_PASS           - Email account password
SMTP_USE_SSL        - Use SSL for SMTP (default: 0)
SMTP_STARTTLS       - Use STARTTLS for SMTP (default: 1)
MAIL_FROM           - From email address
```

---

## 14. KEY FINDINGS & OBSERVATIONS

### Architecture Strengths
1. **Modular design**: Clear separation into blueprints (admin, auth, main, shop)
2. **Service layer**: Business logic separated from routes
3. **Template inheritance**: Reusable base templates and components
4. **Role-based access control**: 4-tier hierarchy system
5. **Configuration management**: Settings stored in database

### Code Quality Issues

#### Critical Issues
1. **Monolithic app.py** (3,139 LOC): Should be split into multiple modules
2. **Monolithic admin routes** (2,532 LOC): Should be organized into sub-blueprints
3. **Code duplication**: app.py and admin_helpers.py duplicate functions
4. **Circular imports**: Risk of circular dependencies between modules
5. **Synchronous email**: Email sending blocks request processing
6. **No transaction management**: Partial failures can corrupt data

#### High Priority Issues
1. **Inconsistent decorators**: Mix of @admin_required and @role_required
2. **Missing input validation**: Limited validation framework
3. **Weak error handling**: Many operations lack try-catch blocks
4. **No pagination**: Large data sets not paginated
5. **Session-based cart**: Lost on logout/browser clear
6. **Debug scripts lingering**: Diagnostic scripts still in codebase
7. **Missing database migrations**: Using raw schema.sql

#### Medium Priority Issues
1. **HaveIBeenPwned API call**: External call could fail/timeout (blocks login)
2. **Hardcoded constants**: Magic strings scattered throughout
3. **SQL injection risks**: While using parameterized queries, some queries are manually built
4. **No rate limiting**: Brute force attacks possible on login/register
5. **HTTPS not enforced**: No explicit SSL/TLS enforcement
6. **No CSRF protection**: Forms lack CSRF tokens (visible in templates)

#### Low Priority Issues
1. **Disposable email list incomplete**: Only 4 services blocked
2. **Legacy route aliases**: Backward compatibility mechanism clutters code
3. **No API versioning**: /api/products could need versioning
4. **Incomplete test coverage**: ~12% coverage ratio

### Security Concerns
1. **Default SECRET_KEY**: "change-me-in-prod" if not set
2. **Password reset token**: 1-hour expiration (could be shorter)
3. **Password requirements**: 12 characters very strict
4. **Email verification**: No resend rate limit
5. **SQL injection**: Some query construction vulnerable
6. **File uploads**: No virus scanning
7. **No audit trail for** sensitive operations beyond order workflow
8. **Role escalation possible**: Permission checks not consistently applied

### Performance Concerns
1. **Synchronous operations**: All emails, PDF generation blocking
2. **N+1 queries possible**: Multiple queries in loops
3. **No database indexing mentioned**: Could impact query performance
4. **Session-based cart**: Overhead of session serialization
5. **No caching layer**: Templates/queries recalculated on each request

### Database Concerns
1. **Schema inconsistencies**: Some referenced tables missing from schema.py
2. **Duplicate authorization fields**: Both `is_admin` and `role` on users
3. **TEXT timestamps**: Should use ISO format or UNIX timestamps consistently
4. **Unclear monetary units**: Integers could be cents or whole units
5. **No created_at on all tables**: Inconsistent audit trail
6. **Postal code format unclear**: Stored as TEXT with unclear format

---

## 15. PRODUCTION READINESS ASSESSMENT

### Critical Blockers for Production
- [ ] Remove debug/diagnostic scripts
- [ ] Implement proper SECRET_KEY configuration
- [ ] Add HTTPS enforcement
- [ ] Implement CSRF protection on forms
- [ ] Add comprehensive error handling
- [ ] Implement transaction management for critical operations
- [ ] Move email to background tasks (async)
- [ ] Add rate limiting (login, register, email)

### Must-Have Before Production
- [ ] Audit all SQL queries for injection vulnerabilities
- [ ] Implement proper logging/monitoring
- [ ] Set up database backup strategy
- [ ] Configure SMTP properly
- [ ] Test all payment flows
- [ ] Security audit of file upload handling
- [ ] Performance testing with realistic load
- [ ] Compliance review (GDPR, PCI DSS if processing cards)

### Should-Have Before Production
- [ ] Refactor large files (app.py, admin/routes.py)
- [ ] Implement proper API documentation
- [ ] Add comprehensive test coverage (target 80%+)
- [ ] Implement caching layer
- [ ] Set up CI/CD pipeline
- [ ] Add monitoring/alerting
- [ ] Implement analytics
- [ ] Add feature flags system

---

## 16. FILE INVENTORY SUMMARY

### Python Source Files (52 total)

```
Root Level (11):
  app.py (3,139)
  config.py (9)
  extensions.py (4)
  database_legacy.py (226)
  diagnose_auth.py (162)
  test_auth_fix.py (47)
  test_settings.py (239)
  run_auth_tests.py (5)
  fix_email.py (14)
  fix_verification.py (14)
  inspect_admin.py (14)

blueprints/ (14):
  __init__.py (1)
  admin/__init__.py (2), routes.py (2,532)
  auth/__init__.py (3), routes.py (218)
  main/__init__.py (3), routes.py (82)
  shop/__init__.py (3), routes.py (184)

database/ (4):
  __init__.py (1)
  db.py (383)
  migrations.py (4)
  schema.py (208)

models/ (8):
  __init__.py (5)
  category.py (16)
  contact.py (6)
  favorites.py (15)
  homepage.py (37)
  order.py (50)
  product.py (50)
  settings.py (47)
  user.py (28)

services/ (9):
  __init__.py (6)
  admin_helpers.py (526)
  auth_service.py (177)
  email_service.py (77)
  home_service.py (170)
  order_service.py (20)
  product_service.py (20)
  shop_service.py (202)
  upload_service.py (29)

tests/ (8):
  test_admin_blueprint_helpers.py (10)
  test_admin_order_view.py (106)
  test_admin_users_management.py (183)
  test_auth_flow.py (235)
  test_auth_security.py (197)
  test_homepage_section_editor.py (96)
  test_order_tracking.py (145)
  test_password_reset_flow.py (58)

utils/ (2):
  __init__.py (1)
  common.py (156)
```

### Template Files (36 total)

**Public Templates (17)**:
- index.html, about.html, contact.html, auth.html, boutique.html, product.html
- cart.html, checkout.html, account.html, account_orders.html
- account_order_detail.html, account_order_tracking.html, favorites.html
- history.html, 404.html, maintenance.html, base.html

**Admin Templates (17)**:
- admin_base.html, admin.html, admin_dashboard.html, admin_products.html
- admin_product_add.html, admin_product_edit.html, admin_categories.html
- admin_homepage.html, admin_homepage_section_form.html, admin_home_hero.html
- admin_about.html, admin_settings.html, admin_users.html
- admin_order_view.html, admin_order_status.html, admin_order_invoice.html
- admin_shipping.html, admin_statistics.html

**Partials (2)**:
- _product_card.html, _product_card_swiper.html

### Static Files
- **CSS**: 4 files (in static/css/ + swiper-homepage.css)
- **JavaScript**: 10 files (in static/js/)
- **Images**: img/ directory
- **Uploads**: uploads/ directory (products/ and media/ subdirs)

---

## 17. CONCLUSION

GoldAura is a **functional e-commerce platform** with:
- ✅ Comprehensive feature set
- ✅ Clear modular architecture
- ✅ Database persistence
- ✅ User authentication & RBAC
- ✅ Admin dashboard with analytics

However, it has **significant architectural and security concerns** that must be addressed before production deployment:
- ⚠️ Massive monolithic files (app.py, admin/routes.py)
- ⚠️ Code duplication (app.py vs admin_helpers.py)
- ⚠️ Limited error handling and validation
- ⚠️ Synchronous email processing
- ⚠️ Security vulnerabilities (CSRF, rate limiting, SQL injection risks)
- ⚠️ Legacy debug code still present
- ⚠️ Insufficient test coverage

**Estimated Time to Production-Ready**: 40-60 hours of refactoring and hardening.

---

**End of Comprehensive Audit Inventory**

