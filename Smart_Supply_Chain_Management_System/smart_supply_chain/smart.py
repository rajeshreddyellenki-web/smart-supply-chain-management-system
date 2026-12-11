"""The 'smart' part: demand forecast and reorder suggestions."""
import math
from datetime import date, timedelta

WINDOW_DAYS = 14   # history used for the forecast
SAFETY_DAYS = 3    # extra buffer stock
COVER_DAYS = 14    # days one order should last after it arrives


def daily_demand(conn, product_id, today=None):
    """Weighted moving average: recent days count more. Today is excluded."""
    today = today or date.today()
    start = today - timedelta(days=WINDOW_DAYS)
    rows = conn.execute(
        "SELECT sale_date, SUM(quantity) AS q FROM sales "
        "WHERE product_id = ? AND sale_date >= ? AND sale_date < ? GROUP BY sale_date",
        (product_id, start.isoformat(), today.isoformat())).fetchall()
    by_day = {r["sale_date"]: r["q"] for r in rows}
    total = weights = 0
    for weight in range(1, WINDOW_DAYS + 1):  # weight 1 = oldest day
        day = (start + timedelta(days=weight - 1)).isoformat()
        total += weight * by_day.get(day, 0)
        weights += weight
    return total / weights


def analyse(conn, today=None):
    """Return every product with its forecast, status and suggested order."""
    result = []
    products = conn.execute(
        "SELECT p.*, s.name AS supplier, s.lead_time_days FROM products p "
        "JOIN suppliers s ON s.id = p.supplier_id ORDER BY p.id").fetchall()
    for p in products:
        demand = daily_demand(conn, p["id"], today)
        incoming = conn.execute(
            "SELECT COALESCE(SUM(quantity), 0) FROM orders "
            "WHERE product_id = ? AND status != 'Delivered'", (p["id"],)).fetchone()[0]
        reorder_point = math.ceil(demand * (p["lead_time_days"] + SAFETY_DAYS))
        target = math.ceil(demand * (p["lead_time_days"] + SAFETY_DAYS + COVER_DAYS))
        available = p["stock"] + incoming
        low = demand > 0 and available <= reorder_point
        item = dict(p)
        item.update(
            daily_demand=round(demand, 1),
            days_left=round(p["stock"] / demand, 1) if demand else None,
            incoming=incoming,
            reorder_point=reorder_point,
            suggested_order=target - available if low else 0,
            status="Reorder" if low else "OK")
        result.append(item)
    return result
