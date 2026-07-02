from datetime import datetime
from models.order import build_order_series as model_build_order_series


def build_order_series(db, period):
    return model_build_order_series(db, period)


def get_order_total(order):
    return order.get("total_eur") or order.get("total") or 0


def get_order_status(order):
    return (order.get("status") or "pending").strip().lower()


def get_order_payment_status(order):
    return (order.get("payment_status") or "pending").strip().lower()


def get_order_created_date(order):
    raw = order.get("created_at") or order.get("created")
    if not raw:
        return None
    if isinstance(raw, datetime):
        return raw
    try:
        return datetime.fromisoformat(str(raw))
    except ValueError:
        return None
