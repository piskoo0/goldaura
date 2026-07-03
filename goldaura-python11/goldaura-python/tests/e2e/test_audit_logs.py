import os


def login_admin(page, base):
    page.goto(f"{base}/login")
    page.fill('input[name="username"]', "goldaura")
    page.fill('input[name="password"]', "230207")
    page.click('form button')
    page.wait_for_load_state("networkidle")


def test_audit_logs_page_loads(page):
    base = os.environ.get('E2E_BASE', 'http://localhost:5000')
    login_admin(page, base)
    response = page.goto(f"{base}/admin/audit-logs")
    assert response and response.status == 200
    assert page.query_selector('h1') and 'Audit' in page.inner_text('h1')
