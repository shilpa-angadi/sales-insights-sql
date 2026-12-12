"""A small intermediate representation for an analytical query, and its SQL.

A question is parsed into a ``QuerySpec`` (metric, optional grouping dimension,
equality filters, time filter, ordering and limit). The spec is turned into SQL
over the fixed sales schema. Filter values come only from validated vocabularies
(regions, categories, 4-digit years), so no free text reaches the SQL string.
"""

from __future__ import annotations

from dataclasses import dataclass, field

METRICS = ("revenue", "units", "orders", "avg_order_value")
DIMENSIONS = ("region", "category", "product", "month")

_METRIC_SQL = {
    "revenue": "SUM(oi.quantity * p.unit_price)",
    "units": "SUM(oi.quantity)",
    "orders": "COUNT(DISTINCT o.id)",
    "avg_order_value": "SUM(oi.quantity * p.unit_price) / COUNT(DISTINCT o.id)",
}
_DIMENSION_SQL = {
    "region": "c.region",
    "category": "p.category",
    "product": "p.name",
    "month": "strftime('%Y-%m', o.order_date)",
}
_FROM = (
    "FROM order_items oi "
    "JOIN orders o ON o.id = oi.order_id "
    "JOIN products p ON p.id = oi.product_id "
    "JOIN customers c ON c.id = o.customer_id"
)


@dataclass(frozen=True)
class QuerySpec:
    metric: str
    dimension: str | None = None
    region: str | None = None
    category: str | None = None
    year: str | None = None
    descending: bool = True
    limit: int | None = None
    filters: tuple[str, ...] = field(default_factory=tuple)  # human-readable, for display


def build_sql(spec: QuerySpec) -> str:
    """Compose SQL for a validated QuerySpec. Raises on an unknown metric/dimension."""
    if spec.metric not in METRICS:
        raise ValueError(f"unknown metric: {spec.metric}")
    metric_sql = _METRIC_SQL[spec.metric]

    select_parts: list[str] = []
    group_sql = ""
    order_sql = ""
    if spec.dimension is not None:
        if spec.dimension not in DIMENSIONS:
            raise ValueError(f"unknown dimension: {spec.dimension}")
        dim_sql = _DIMENSION_SQL[spec.dimension]
        select_parts.append(f"{dim_sql} AS {spec.dimension}")
        group_sql = f" GROUP BY {dim_sql}"
    select_parts.append(f"{metric_sql} AS {spec.metric}")

    where = _where(spec)
    # Ordering: grouped queries order by the metric; a month breakdown reads better by time.
    if spec.dimension == "month":
        order_sql = " ORDER BY month ASC"
    elif spec.dimension is not None:
        direction = "DESC" if spec.descending else "ASC"
        order_sql = f" ORDER BY {spec.metric} {direction}"
    limit_sql = f" LIMIT {int(spec.limit)}" if spec.limit else ""

    return f"SELECT {', '.join(select_parts)} {_FROM}{where}{group_sql}{order_sql}{limit_sql}"


def _where(spec: QuerySpec) -> str:
    clauses: list[str] = []
    if spec.region is not None:
        clauses.append(f"c.region = '{_safe(spec.region)}'")
    if spec.category is not None:
        clauses.append(f"p.category = '{_safe(spec.category)}'")
    if spec.year is not None:
        if not (spec.year.isdigit() and len(spec.year) == 4):
            raise ValueError(f"bad year: {spec.year}")
        clauses.append(f"strftime('%Y', o.order_date) = '{spec.year}'")
    return (" WHERE " + " AND ".join(clauses)) if clauses else ""


def _safe(value: str) -> str:
    # Values arrive only from fixed vocabularies; reject anything with a quote as defence in depth.
    if "'" in value or '"' in value or ";" in value:
        raise ValueError(f"unsafe filter value: {value!r}")
    return value
