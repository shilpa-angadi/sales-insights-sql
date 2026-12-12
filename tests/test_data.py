"""The synthetic database is well-formed and deterministic."""

from __future__ import annotations

from salesql.data import in_memory


def test_row_counts_and_determinism() -> None:
    a = in_memory(seed=0)
    assert a.execute("SELECT COUNT(*) FROM customers").fetchone()[0] == 60
    assert a.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 24
    assert a.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 1200
    assert a.execute("SELECT COUNT(*) FROM order_items").fetchone()[0] > 1200  # 1-4 items per order

    rev_a = a.execute(
        "SELECT SUM(oi.quantity * p.unit_price) FROM order_items oi JOIN products p ON p.id=oi.product_id"
    ).fetchone()[0]
    b = in_memory(seed=0)
    rev_b = b.execute(
        "SELECT SUM(oi.quantity * p.unit_price) FROM order_items oi JOIN products p ON p.id=oi.product_id"
    ).fetchone()[0]
    assert rev_a == rev_b  # same seed -> identical data


def test_every_item_has_valid_foreign_keys() -> None:
    conn = in_memory(seed=0)
    orphan = conn.execute(
        "SELECT COUNT(*) FROM order_items oi "
        "LEFT JOIN orders o ON o.id=oi.order_id LEFT JOIN products p ON p.id=oi.product_id "
        "WHERE o.id IS NULL OR p.id IS NULL"
    ).fetchone()[0]
    assert orphan == 0
