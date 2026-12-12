"""SQL building: valid output executes; bad specs are rejected."""

from __future__ import annotations

import pytest

from salesql.data import in_memory
from salesql.query import QuerySpec, build_sql


def test_builds_executable_sql() -> None:
    sql = build_sql(QuerySpec(metric="revenue", dimension="region"))
    conn = in_memory(seed=0)
    rows = conn.execute(sql).fetchall()
    assert len(rows) == 4  # four regions
    assert all(isinstance(r[1], float) for r in rows)


def test_unknown_metric_raises() -> None:
    with pytest.raises(ValueError, match="unknown metric"):
        build_sql(QuerySpec(metric="profit"))


def test_rejects_unsafe_filter_value() -> None:
    with pytest.raises(ValueError, match="unsafe filter value"):
        build_sql(QuerySpec(metric="revenue", region="North' OR '1'='1"))


def test_rejects_bad_year() -> None:
    with pytest.raises(ValueError, match="bad year"):
        build_sql(QuerySpec(metric="revenue", year="24"))
