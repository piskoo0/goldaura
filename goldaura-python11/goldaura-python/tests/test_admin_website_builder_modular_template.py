from flask import render_template

from services.page_builder_service import get_page_editor_state, list_media_assets, sync_page_registry
from services.website_builder_service import get_builder_component_library, sync_builder_foundation


def _builder_context(app):
    db = app.get_db()
    sync_builder_foundation(db=db)
    registry = sync_page_registry(flask_app=app.app, db=db)
    assert registry
    page_key = registry[0]["page_key"]
    state = get_page_editor_state(page_key, flask_app=app.app, db=db)
    components = get_builder_component_library(db=db)
    assets = list_media_assets()
    return {
        "builder_pages": registry,
        "builder_components": components,
        "builder_media_assets": assets,
        "builder_state": state,
        "active_builder_page_key": page_key,
    }


def test_admin_website_builder_modular_template_renders(app):
    with app.app.app_context():
        with app.app.test_request_context("/admin/website-builder"):
            html = render_template(
                "admin_website_builder_modular.html",
                **_builder_context(app),
            )

    assert 'data-builder-architecture="modular"' in html
    assert "builder-shell--modular" in html
    assert "js/builder_modular/builder-bootstrap.js" in html


def test_admin_website_builder_now_uses_modular_template(app):
    with app.app.app_context():
        with app.app.test_request_context("/admin/website-builder"):
            html = render_template(
                "admin_website_builder.html",
                **_builder_context(app),
            )

    assert 'data-builder-architecture="modular"' in html
    assert "builder-toolbar--modular" in html
    assert "js/builder_modular/builder-bootstrap.js" in html


def test_admin_website_builder_route_renders_modular_builder(auth_admin):
    response = auth_admin.get("/admin/website-builder")

    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert 'data-builder-architecture="modular"' in html
    assert "builder-shell--modular" in html
    assert "builder-history-strip" in html
    assert "data-builder-component-categories" in html
