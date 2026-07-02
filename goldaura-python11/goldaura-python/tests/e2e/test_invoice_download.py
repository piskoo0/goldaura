import os
import time
import pytest

# This test assumes a running app on http://localhost:5000 and an order with id=1
# It also assumes admin pages are accessible (set up auth/session if needed)

from playwright.sync_api import sync_playwright


def test_invoice_download(tmp_path):
    base = os.environ.get('E2E_BASE', 'http://localhost:5000')
    oid = os.environ.get('E2E_ORDER_ID', '1')
    download_dir = tmp_path / 'downloads'
    download_dir.mkdir()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(accept_downloads=True, downloads_path=str(download_dir))
        page = context.new_page()
        # Navigate to invoice page (may require authentication in your environment)
        page.goto(f"{base}/admin/orders/{oid}/invoice")
        # Click the download button with id 'downloadPdfBtn'
        try:
            with page.expect_download(timeout=10000) as download_info:
                page.click('a#downloadPdfBtn')
            download = download_info.value
            path = download.path()
            assert path is not None and os.path.exists(path)
        finally:
            context.close()
            browser.close()
