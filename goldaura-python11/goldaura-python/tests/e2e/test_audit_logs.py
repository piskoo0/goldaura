import os
import pytest
from playwright.sync_api import sync_playwright


def test_audit_logs_page_loads(tmp_path):
    base = os.environ.get('E2E_BASE', 'http://localhost:5000')
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()
        page.goto(f"{base}/admin/audit-logs")
        assert page.status == 200
        assert page.query_selector('h1') and 'Audit Logs' in page.inner_text('h1')
        context.close()
        browser.close()
