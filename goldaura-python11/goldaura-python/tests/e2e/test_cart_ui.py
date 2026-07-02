import os
import time
import subprocess
import requests
import pytest


@pytest.fixture(scope="session")
def base_url():
    return os.environ.get("BASE_URL", "http://127.0.0.1:5000")


def wait_for_server(url, timeout=10):
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            r = requests.get(url, timeout=1)
            if r.status_code == 200:
                return True
        except Exception:
            pass
        time.sleep(0.5)
    return False


def parse_money(text):
    # Expect format like "129,00 MAD" or "129.00 MAD" or "129 MAD"
    s = text.replace('\xa0', ' ').strip()
    s = s.split()[0]
    s = s.replace(',', '.').replace('MAD', '').strip()
    try:
        return float(s.replace('DH', '').strip())
    except Exception:
        return 0.0


def test_cart_add_update_remove_ui(page, base_url):
    # Ensure server available
    assert wait_for_server(base_url + "/boutique"), "Server not responding"

    # Go to boutique and add first product
    page.goto(base_url + "/boutique")
    # Click the first add button
    page.click('form[action^="/cart/add"] >> button')

    # Open cart
    page.goto(base_url + "/cart")

    # Get unit price and compute expected values
    unit_text = page.locator('tr[data-product-id] td:nth-child(3)').first.inner_text()
    unit_price = parse_money(unit_text)

    qty_input = page.locator('.cart-qty-input').first
    # change qty to 3
    qty_input.fill('3')
    qty_input.dispatch_event('change')

    # wait for subtotal update
    page.wait_for_selector('#cart-subtotal')
    subtotal_text = page.locator('#cart-subtotal').inner_text()
    subtotal = parse_money(subtotal_text)
    assert subtotal == pytest.approx(unit_price * 3, rel=0.01)

    # set qty to 0 -> row removed
    qty_input.fill('0')
    qty_input.dispatch_event('change')
    # wait a moment for removal
    page.wait_for_timeout(500)
    assert page.locator('tr[data-product-id]').count() == 0
