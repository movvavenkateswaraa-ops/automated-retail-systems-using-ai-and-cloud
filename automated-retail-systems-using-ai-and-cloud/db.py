"""SQLite storage layer (swap the connection for Cloud SQL / RDS / DynamoDB in production)."""
import os
import random
import sqlite3
from datetime import date, timedelta

DB_PATH = os.environ.get("DB_PATH", "retail.db")

PRODUCTS = [("milk", 2.5, 40), ("bread", 1.8, 30), ("coffee", 7.0, 25),
            ("rice", 3.2, 60), ("soap", 1.5, 20), ("butter", 4.0, 15)]


def conn():
    c = sqlite3.connect(DB_PATH)
    c.row_factory = sqlite3.Row
    return c


def init_db(seed: bool = True):
    with conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS products(sku TEXT PRIMARY KEY, price REAL, stock INT);
        CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY AUTOINCREMENT, day TEXT);
        CREATE TABLE IF NOT EXISTS order_items(order_id INT, sku TEXT, qty INT);
        """)
        if seed and not c.execute("SELECT 1 FROM products").fetchone():
            c.executemany("INSERT INTO products VALUES(?,?,?)", PRODUCTS)
            _seed_history(c)


def _seed_history(c, days: int = 30):
    """Generate fake sales history so the AI models have data to learn from."""
    rng = random.Random(1)
    bundles = [["bread", "butter", "milk"], ["coffee", "milk"], ["rice", "soap"]]
    for d in range(days, 0, -1):
        day = (date.today() - timedelta(days=d)).isoformat()
        for _ in range(rng.randint(8, 15)):
            oid = c.execute("INSERT INTO orders(day) VALUES(?)", (day,)).lastrowid
            items = rng.choice(bundles) if rng.random() < 0.7 else [rng.choice(PRODUCTS)[0]]
            for sku in items:
                c.execute("INSERT INTO order_items VALUES(?,?,?)", (oid, sku, rng.randint(1, 3)))
