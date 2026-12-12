"""Held-out question -> gold-SQL pairs for measuring execution accuracy.

The gold SQL is written by hand to be correct for the natural reading of each
question, independently of the engine. Some questions use phrasings the
rule-based engine is not built to handle ("which region had the most sales?",
relative times like "last year") — they are kept in on purpose so the measured
accuracy is honest and the failure modes are documented, not hidden.
"""

from __future__ import annotations

from dataclasses import dataclass

_FROM = (
    "FROM order_items oi "
    "JOIN orders o ON o.id = oi.order_id "
    "JOIN products p ON p.id = oi.product_id "
    "JOIN customers c ON c.id = o.customer_id"
)


@dataclass(frozen=True)
class Case:
    question: str
    gold_sql: str


def _rev(extra: str = "") -> str:
    return f"SELECT SUM(oi.quantity * p.unit_price) {_FROM}{extra}"


EVAL_CASES: tuple[Case, ...] = (
    # --- straightforward: metric only ---
    Case("What is the total revenue?", _rev()),
    Case("How many units were sold?", f"SELECT SUM(oi.quantity) {_FROM}"),
    Case("How many orders were placed?", f"SELECT COUNT(DISTINCT o.id) {_FROM}"),
    Case("What is the average order value?", f"SELECT SUM(oi.quantity * p.unit_price) / COUNT(DISTINCT o.id) {_FROM}"),
    # --- filters ---
    Case("What is the revenue in the North region?", _rev(" WHERE c.region = 'North'")),
    Case("Total sales in the East?", _rev(" WHERE c.region = 'East'")),
    Case("How much revenue for Widgets?", _rev(" WHERE p.category = 'Widgets'")),
    Case("What was the revenue in 2024?", _rev(" WHERE strftime('%Y', o.order_date) = '2024'")),
    # --- group-by dimensions ---
    Case("Show revenue by region", f"SELECT c.region, SUM(oi.quantity * p.unit_price) {_FROM} GROUP BY c.region"),
    Case("Revenue per category", f"SELECT p.category, SUM(oi.quantity * p.unit_price) {_FROM} GROUP BY p.category"),
    Case("Units sold by category", f"SELECT p.category, SUM(oi.quantity) {_FROM} GROUP BY p.category"),
    Case(
        "Average order value by region",
        f"SELECT c.region, SUM(oi.quantity * p.unit_price) / COUNT(DISTINCT o.id) {_FROM} GROUP BY c.region",
    ),
    Case(
        "Monthly revenue in 2024",
        f"SELECT strftime('%Y-%m', o.order_date) AS m, SUM(oi.quantity * p.unit_price) {_FROM} "
        "WHERE strftime('%Y', o.order_date) = '2024' GROUP BY m ORDER BY m ASC",
    ),
    Case(
        "Monthly orders trend",
        f"SELECT strftime('%Y-%m', o.order_date) AS m, COUNT(DISTINCT o.id) {_FROM} GROUP BY m ORDER BY m ASC",
    ),
    # --- top / bottom with ordering + limit ---
    Case(
        "Top 5 products by revenue",
        f"SELECT p.name, SUM(oi.quantity * p.unit_price) AS r {_FROM} GROUP BY p.name ORDER BY r DESC LIMIT 5",
    ),
    Case(
        "Bottom 5 products by revenue",
        f"SELECT p.name, SUM(oi.quantity * p.unit_price) AS r {_FROM} GROUP BY p.name ORDER BY r ASC LIMIT 5",
    ),
    Case(
        "Top 3 regions by revenue",
        f"SELECT c.region, SUM(oi.quantity * p.unit_price) AS r {_FROM} GROUP BY c.region ORDER BY r DESC LIMIT 3",
    ),
    Case(
        "Revenue by region in 2023",
        f"SELECT c.region, SUM(oi.quantity * p.unit_price) {_FROM} "
        "WHERE strftime('%Y', o.order_date) = '2023' GROUP BY c.region",
    ),
    # --- deliberately hard phrasings (expected to miss; kept for honesty) ---
    Case(
        "Which region had the most sales?",
        f"SELECT c.region, SUM(oi.quantity * p.unit_price) AS r {_FROM} GROUP BY c.region ORDER BY r DESC LIMIT 1",
    ),
    Case(
        "What were our best-selling products last year?",
        f"SELECT p.name, SUM(oi.quantity) AS u {_FROM} "
        "WHERE strftime('%Y', o.order_date) = '2024' GROUP BY p.name ORDER BY u DESC LIMIT 5",
    ),
)
