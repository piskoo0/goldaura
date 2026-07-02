from flask import Flask


def init_extensions(app: Flask) -> None:
    from database import close_db
    app.teardown_appcontext(close_db)
