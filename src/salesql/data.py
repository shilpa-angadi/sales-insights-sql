"""A small synthetic sales database, generated deterministically in SQLite.

Schema (a classic star-ish layout):

    customers(id, name, region)
    products(id, name, category, unit_price)
    orders(id, customer_id, order_date)          -- order_date is 'YYYY-MM-DD'
    order_items(order_id, product_id, quantity)

Revenue of a line is quantity * unit_price. No external data or keys are needed;
the generator is seeded so every run (and CI) sees the exact same numbers.
"""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta
from random import Random

REGIONS = ("North", "South", "East", "West")
CATEGORIES = ("Widgets", "Gadgets", "Gizmos", "Sprockets")
_START = date(2023, 1, 1)
_END = date(2024, 12, 31)

SCHEMA = """
CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, region TEXT);
CREATE TABLE products (id INTEGER PRIMARY KEY, name TEXT, category TEXT, unit_price REAL);
CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER, order_date TEXT);
CREATE TABLE order_items (order_id INTEGER, product_id INTEGER, quantity INTEGER);
"""


def build_database(
    conn: sqlite3.Connection,
    *,
    seed: int = 0,
    n_customers: int = 60,
    n_products: int = 24,
    n_orders: int = 1200,
) -> None:
    """Create the schema and fill it with deterministic synthetic rows."""
    rng = Random(seed)
    conn.executescript(SCHEMA)

    customers = [(i, f"Customer {i:03d}", rng.choice(REGIONS)) for i in range(1, n_customers + 1)]
    conn.executemany("INSERT INTO customers VALUES (?, ?, ?)", customers)

    products = [
        (i, f"Product {i:03d}", CATEGORIES[(i - 1) % len(CATEGORIES)], round(rng.uniform(5.0, 200.0), 2))
        for i in range(1, n_products + 1)
    ]
    conn.executemany("INSERT INTO products VALUES (?, ?, ?, ?)", products)

    span = (_END - _START).days
    orders = []
    items = []
    for oid in range(1, n_orders + 1):
        cust = rng.randint(1, n_customers)
        order_date = (_START + timedelta(days=rng.randint(0, span))).isoformat()
        orders.append((oid, cust, order_date))
        for _ in range(rng.randint(1, 4)):
            items.append((oid, rng.randint(1, n_products), rng.randint(1, 10)))
    conn.executemany("INSERT INTO orders VALUES (?, ?, ?)", orders)
    conn.executemany("INSERT INTO order_items VALUES (?, ?, ?)", items)
    conn.commit()


def in_memory(*, seed: int = 0) -> sqlite3.Connection:
    """A fresh in-memory database, already populated."""
    conn = sqlite3.connect(":memory:")
    build_database(conn, seed=seed)
    return conn
