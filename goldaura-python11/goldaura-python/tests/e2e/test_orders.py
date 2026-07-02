import os
from playwright.sync_api import sync_playwright


def test_orders_page_loads():
    base = os.environ.get('E2E_BASE', 'http://localhost:5000')
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()
        page.goto(f"{base}/admin/orders")
        assert page.status == 200
        assert page.query_selector('h1')
        context.close()
        browser.close()
