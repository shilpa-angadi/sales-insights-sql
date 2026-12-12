"""A deterministic, schema-grounded natural-language-to-SQL engine.

This is intentionally a rule-based parser, not an LLM: it maps keywords to the
fixed sales schema's metrics, dimensions and filters. That keeps the project
keyless and reproducible, and makes its limits honest — unusual phrasings it
cannot map return ``None`` (an abstention) rather than a wrong guess. The
``Engine`` protocol means an LLM translator could be dropped in behind the same
interface; the shipped, evaluated engine is the rule-based one.
"""

from __future__ import annotations

import re
from typing import Protocol, runtime_checkable

from salesql.data import CATEGORIES, REGIONS
from salesql.query import QuerySpec, build_sql

_REGION_BY_WORD = {r.lower(): r for r in REGIONS}
_CATEGORY_BY_WORD = {c.lower(): c for c in CATEGORIES}

_METRIC_PATTERNS = (
    ("avg_order_value", ("average order value", "avg order value", "aov", "average order")),
    ("units", ("units", "quantity", "quantities", "items sold", "how many items", "how many units")),
    ("orders", ("number of orders", "how many orders", "order count", "orders")),
    ("revenue", ("revenue", "sales", "how much", "turnover", "earned", "income")),
)
_DIMENSION_PATTERNS = (
    ("month", ("by month", "per month", "monthly", "over time", "trend", "each month")),
    ("region", ("by region", "per region", "each region", "across regions")),
    ("category", ("by category", "per category", "each category", "across categories")),
    ("product", ("by product", "per product", "each product", "products")),
)


@runtime_checkable
class Engine(Protocol):
    name: str

    def translate(self, question: str) -> QuerySpec | None: ...


class RuleEngine:
    name = "rule-based"

    def translate(self, question: str) -> QuerySpec | None:
        q = question.lower().strip()

        metric = _first_match(q, _METRIC_PATTERNS)
        dimension = _first_match(q, _DIMENSION_PATTERNS)

        region = next((full for word, full in _REGION_BY_WORD.items() if re.search(rf"\b{word}\b", q)), None)
        category = next((full for word, full in _CATEGORY_BY_WORD.items() if re.search(rf"\b{word}\b", q)), None)
        year_match = re.search(r"\b(20\d\d)\b", q)
        year = year_match.group(1) if year_match else None

        # Bare plural nouns ("top 3 regions", "revenue by categories") name a grouping
        # dimension when the explicit "by X" phrasing is absent. A specific region or
        # category *name* means a filter, so it blocks that noun from becoming a grouping.
        if dimension is None:
            if region is None and re.search(r"\bregions?\b", q):
                dimension = "region"
            elif category is None and re.search(r"\bcategor(?:y|ies)\b", q):
                dimension = "category"
            elif re.search(r"\bproducts?\b", q) or re.search(r"\bitems?\b", q):
                dimension = "product"
            elif re.search(r"\bmonths?\b", q):
                dimension = "month"

        descending = not any(w in q for w in ("bottom", "lowest", "least", "worst", "fewest"))
        top_bottom = any(w in q for w in ("top", "bottom", "highest", "lowest", "best", "worst"))
        num_match = re.search(r"\b(?:top|bottom)\s+(\d+)\b", q)
        limit: int | None = None
        if num_match:
            limit = int(num_match.group(1))
        elif top_bottom and dimension is not None:
            limit = 5

        # A region/category word is a filter, not a grouping, unless we grouped by it explicitly.
        if dimension == "region":
            region = None
        if dimension == "category":
            category = None

        if metric is None and dimension is None and region is None and category is None:
            return None  # nothing recognisable -> abstain

        return QuerySpec(
            metric=metric or "revenue",
            dimension=dimension,
            region=region,
            category=category,
            year=year,
            descending=descending,
            limit=limit,
            filters=_describe(region, category, year),
        )

    def to_sql(self, question: str) -> str | None:
        spec = self.translate(question)
        return build_sql(spec) if spec is not None else None


def _first_match(q: str, patterns: tuple[tuple[str, tuple[str, ...]], ...]) -> str | None:
    for label, phrases in patterns:
        if any(phrase in q for phrase in phrases):
            return label
    return None


def _describe(region: str | None, category: str | None, year: str | None) -> tuple[str, ...]:
    out: list[str] = []
    if region:
        out.append(f"region={region}")
    if category:
        out.append(f"category={category}")
    if year:
        out.append(f"year={year}")
    return tuple(out)
