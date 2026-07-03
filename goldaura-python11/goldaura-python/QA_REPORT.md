# GOLD Aura QA Report

Date: 2026-07-03

## Summary

- Backend/unit/integration suite: 90 passed, 4 skipped by default.
- Browser E2E suite: 4 passed.
- Automated Playwright crawl covered public pages, admin pages, mobile spot checks, Website Builder tabs, responsive preview controls, zoom controls, and command palette.
- Console errors found after fixes: none.
- Network/request failures found after fixes: none.

## Issues Found And Fixed

### 1. Admin Settings Could Not Save

1. Page: `/admin/settings`
2. Button/control: Save settings form
3. Expected behavior: Settings persist and success feedback appears.
4. Actual behavior: Save failed with `sqlite3.OperationalError: 51 values for 50 columns`.
5. Root cause: The `INSERT INTO settings` statement had one more placeholder than columns.
6. Severity: Critical
7. Files responsible: `blueprints/admin/routes.py`
8. Proposed fix: Match the settings insert placeholder count to the 50 inserted columns.
9. Verification: `test_settings.py` passed.

### 2. Customer Details Endpoint Crashed

1. Page: `/admin/users`
2. Button/control: Customer details action
3. Expected behavior: Customer summary JSON returns successfully.
4. Actual behavior: Endpoint crashed with `AttributeError: 'sqlite3.Row' object has no attribute 'get'`.
5. Root cause: The route treated a `sqlite3.Row` as a dict-like object with `.get()`.
6. Severity: High
7. Files responsible: `blueprints/admin/routes.py`
8. Proposed fix: Access row values with `user["phone"]`.
9. Verification: `tests/test_admin_users_management.py::TestAdminUsersManagement::test_user_details_endpoint_returns_summary_payload` passed.

### 3. Homepage Section AJAX Failed In Script/Test Context

1. Page: `/admin/homepage`
2. Button/control: Add/remove product from homepage section
3. Expected behavior: AJAX add/remove returns `{ "ok": true }`.
4. Actual behavior: Add action failed with a foreign-key error when setup writes happened outside a Flask request context.
5. Root cause: Outside-context database helper connections were not autocommit, so setup/script writes could remain invisible to request-scoped connections.
6. Severity: Medium
7. Files responsible: `database/db.py`
8. Proposed fix: Use autocommit for outside-app-context database connections while keeping request-scoped connections unchanged.
9. Verification: `tests/test_homepage_sections_ajax.py` passed.

### 4. Checkout Stored Normalized Phone Instead Of Submitted Display Value

1. Page: `/checkout`
2. Button/control: Place order form
3. Expected behavior: The order stores the phone value submitted by the customer after validation.
4. Actual behavior: The order stored `+212...`, while checkout/account expectations used the local submitted value.
5. Root cause: Checkout normalized the phone before persisting the order record.
6. Severity: Medium
7. Files responsible: `blueprints/shop/routes.py`
8. Proposed fix: Persist the validated submitted phone value and leave formatting to display helpers.
9. Verification: `tests/test_order_tracking.py::TestOrderTracking::test_checkout_prefills_logged_in_customer_information` passed.

### 5. Browser E2E Tests Did Not Exercise Real App Correctly

1. Page: Admin audit/orders/invoice E2E coverage
2. Button/control: Login, admin order links, invoice download
3. Expected behavior: E2E tests authenticate and verify real app pages.
4. Actual behavior: Tests used `page.status`, anonymous admin access assumptions, a non-existent `/admin/orders` list route, and mixed manual Playwright sessions with pytest-playwright fixtures.
5. Root cause: Test implementation drifted from current Playwright API and current GOLD Aura routes.
6. Severity: Medium
7. Files responsible: `tests/e2e/test_audit_logs.py`, `tests/e2e/test_orders.py`, `tests/e2e/test_invoice_download.py`
8. Proposed fix: Use pytest-playwright `page` fixture, authenticate through `/login`, assert `page.goto()` response status, use `/history` for the orders list, and seed an invoice order when needed.
9. Verification: `python -m pytest --run-e2e tests/e2e` passed.

### 6. Website Builder Zoom Fit Button Was Blocked

1. Page: `/admin/website-builder`
2. Button/control: Bottom zoom `Fit` button
3. Expected behavior: `Fit` is clickable and updates preview zoom.
4. Actual behavior: The visible button was intercepted by the Timeline strip.
5. Root cause: The compressed bottom status bar allowed the history strip to overlap the zoom controls.
6. Severity: High
7. Files responsible: `static/css/admin_website_builder_modular.css`
8. Proposed fix: Give zoom controls a non-shrinking click area, constrain the history strip, and hide overflow in the bottom strip.
9. Verification: Playwright builder check clicked `75%`, `Fit`, `100%`, opened command palette, switched all sidebar tabs, and switched desktop/tablet/mobile with no console errors.

## Verification Commands

```powershell
python -m pytest
$env:BASE_URL='http://127.0.0.1:5000'; $env:E2E_BASE='http://127.0.0.1:5000'; python -m pytest --run-e2e tests/e2e
```

## Remaining Note

There is one non-blocking warning in the test suite: `datetime.utcnow()` is deprecated in `services/auth_service.py`. It does not currently break functionality, but it should be modernized in a future maintenance pass.
