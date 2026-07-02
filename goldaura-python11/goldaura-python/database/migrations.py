from .db import DB_PATH


def run_migrations():
    from .db import init_db
    init_db()
