"""Business actions: add records, record sales, manage orders."""
from datetime import date, timedelta

NEXT_STATUS = {"Ordered": "Shipped", "Shipped": "Delivered"}


def _text(data, key):
    value = str(data.get(key, "")).strip()
    if not value:
        raise ValueError(f"{key} is required")
    return value


def _number(data, key, minimum=0, cast=int):
    try:
        value = cast(str(data.get(key, "")).strip())
    except ValueError:
        raise ValueError(f"{key} must be a number")
    if not minimum <= value <= 1_000_000_000:
        raise ValueError(f"{key} must be between {minimum} and 1000000000")
    return value


def _find(conn, table, row_id):
    # table names come only from this file, never from user input
    row = conn.execute(f"SELECT * FROM {table} WHERE id = ?", (row_id,)).fetchone()
    if row is None:
        raise ValueError(f"No record with id {row_id} in {table}")
    return row


def add_supplier(conn, data):
    conn.execute(
        "INSERT INTO suppliers (name, contact, lead_time_days) VALUES (?, ?, ?)",
        (_text(data, "name"), str(data.get("contact", "")).strip(),
         _number(data, "lead_time_days")))


def add_product(conn, data):
    supplier = _find(conn, "suppliers", _number(data, "supplier_id", 1))
    conn.execute(
        "INSERT INTO products (name, stock, price, supplier_id) VALUES (?, ?, ?, ?)",
        (_text(data, "name"), _number(data, "stock"),
         _number(data, "price", cast=float), supplier["id"]))


def record_sale(conn, data):
    product = _find(conn, "products", _number(data, "product_id", 1))
    qty = _number(data, "quantity", 1)
    # one conditional update, so two sales cannot oversell the same stock
    cur = conn.execute("UPDATE products SET stock = stock - ? WHERE id = ? AND stock >= ?",
                       (qty, product["id"], qty))
    if cur.rowcount == 0:
        raise ValueError(f"Only {product['stock']} units in stock")
    conn.execute("INSERT INTO sales (product_id, quantity, sale_date) VALUES (?, ?, ?)",
                 (product["id"], qty, date.today().isoformat()))


def place_order(conn, data):
    product = _find(conn, "products", _number(data, "product_id", 1))
    supplier = _find(conn, "suppliers", product["supplier_id"])
    today = date.today()
    expected = today + timedelta(days=min(supplier["lead_time_days"], 3650))
    conn.execute(
        "INSERT INTO orders (product_id, quantity, order_date, expected_date) "
        "VALUES (?, ?, ?, ?)",
        (product["id"], _number(data, "quantity", 1), today.isoformat(), expected.isoformat()))


def advance_order(conn, data):
    order = _find(conn, "orders", _number(data, "order_id", 1))
    new_status = NEXT_STATUS.get(order["status"])
    if not new_status:
        raise ValueError("Order is already delivered")
    cur = conn.execute("UPDATE orders SET status = ? WHERE id = ? AND status = ?",
                       (new_status, order["id"], order["status"]))
    if cur.rowcount and new_status == "Delivered":
        conn.execute("UPDATE products SET stock = stock + ? WHERE id = ?",
                     (order["quantity"], order["product_id"]))


ACTIONS = {
    "/api/suppliers": add_supplier,
    "/api/products": add_product,
    "/api/sales": record_sale,
    "/api/orders": place_order,
    "/api/orders/advance": advance_order,
}
