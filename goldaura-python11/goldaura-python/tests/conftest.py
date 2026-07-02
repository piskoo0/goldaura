import os
import tempfile

import pytest

import app as app_module
from services.auth_service import register_user


@pytest.fixture()
def app():
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)

    previous_db_path = app_module.DB_PATH
    app_module.DB_PATH = db_path
    app_module.app.config.update(TESTING=True)

    with app_module.app.app_context():
        app_module.init_db()

    try:
        yield app_module
    finally:
        try:
            with app_module.app.app_context():
                app_module.get_db().close()
        except Exception:
            pass
        try:
            os.remove(db_path)
        except OSError:
            pass
        app_module.DB_PATH = previous_db_path


@pytest.fixture()
def client(app):
    return app.app.test_client()


@pytest.fixture()
def auth_client(app, client):
    with app.app.app_context():
        user_id = register_user(
            "fixtureuser",
            "fixture@example.com",
            "StrongPass1!",
            "Fixture User",
            "",
            is_verified=True,
        )

    with client.session_transaction() as sess:
        sess["user_id"] = user_id

    return client


@pytest.fixture()
def auth_admin(app, client):
    with app.app.app_context():
        user_id = register_user(
            "fixtureadmin",
            "fixtureadmin@example.com",
            "StrongPass1!",
            "Fixture Admin",
            "",
            is_verified=True,
        )
        app.get_db().execute(
            "UPDATE users SET role=?, is_admin=1 WHERE id=?",
            ("administrator", user_id),
        )
        app.get_db().commit()

    with client.session_transaction() as sess:
        sess["user_id"] = user_id

    return client


def pytest_addoption(parser):
    parser.addoption("--run-e2e", action="store_true", default=False, help="run browser-based end-to-end tests")


def pytest_collection_modifyitems(config, items):
    if config.getoption("--run-e2e"):
        return

    skip_e2e = pytest.mark.skip(reason="end-to-end tests require a running browser app; run with --run-e2e")
    for item in items:
        if "e2e" in str(item.fspath):
            item.add_marker(skip_e2e)
