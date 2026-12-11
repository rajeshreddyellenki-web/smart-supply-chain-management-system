"""SQLite setup and sample data."""
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

DB_PATH = Path(__file__).parent / "supply_chain.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS suppliers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    contact TEXT NOT NULL DEFAULT '',
    lead_time_days INTEGER NOT NULL CHECK (lead_time_days >= 0)
);
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    stock INTEGER NOT NULL CHECK (stock >= 0),
    price REAL NOT NULL CHECK (price >= 0),
    supplier_id INTEGER NOT NULL REFERENCES suppliers(id)
);
CREATE TABLE IF NOT EXISTS sales (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    sale_date TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    status TEXT NOT NULL DEFAULT 'Ordered',
    order_date TEXT NOT NULL,
    expected_date TEXT NOT NULL
);
"""


def connect(path=None):
    conn = sqlite3.connect(path or DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(path=None):
    """Create tables and add demo data the first time."""
    conn = connect(path)
    with conn:
        conn.executescript(SCHEMA)
        if conn.execute("SELECT COUNT(*) FROM suppliers").fetchone()[0] == 0:
            seed(conn)
    conn.close()


def seed(conn):
    conn.executemany(
        "INSERT INTO suppliers (name, contact, lead_time_days) VALUES (?, ?, ?)",
        [("Alpha Traders", "alpha@example.com", 5),
         ("Beta Logistics", "beta@example.com", 8),
         ("Gamma Industries", "gamma@example.com", 3)])
    conn.executemany(
        "INSERT INTO products (name, stock, price, supplier_id) VALUES (?, ?, ?, ?)",
        [("Laptop", 25, 45000, 1), ("Keyboard", 200, 800, 2),
         ("Monitor", 12, 9500, 1), ("Mouse", 40, 400, 3),
         ("Printer", 30, 7200, 2)])
    rng = random.Random(42)  # same demo data on every fresh start
    averages = {1: 3, 2: 6, 3: 2, 4: 8, 5: 1}
    for product_id, avg in averages.items():
        for days_ago in range(30, 0, -1):
            qty = max(0, avg + rng.randint(-2, 2))
            if qty:
                day = (date.today() - timedelta(days=days_ago)).isoformat()
                conn.execute(
                    "INSERT INTO sales (product_id, quantity, sale_date) VALUES (?, ?, ?)",
                    (product_id, qty, day))
