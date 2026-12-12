"""The rule engine maps questions to the right query spec (and abstains honestly)."""

from __future__ import annotations

from salesql.engine import RuleEngine

engine = RuleEngine()


def test_scalar_metric_no_dimension() -> None:
    spec = engine.translate("What is the total revenue?")
    assert spec is not None
    assert spec.metric == "revenue"
    assert spec.dimension is None


def test_group_by_region() -> None:
    spec = engine.translate("Show revenue by region")
    assert spec is not None and spec.dimension == "region"
    assert spec.region is None  # grouping, not a filter


def test_region_name_is_a_filter_not_a_grouping() -> None:
    spec = engine.translate("What is the revenue in the North region?")
    assert spec is not None
    assert spec.region == "North"
    assert spec.dimension is None


def test_top_n_products() -> None:
    spec = engine.translate("Top 5 products by revenue")
    assert spec is not None
    assert spec.dimension == "product" and spec.limit == 5 and spec.descending is True


def test_bottom_n_is_ascending() -> None:
    spec = engine.translate("Bottom 3 products by revenue")
    assert spec is not None
    assert spec.limit == 3 and spec.descending is False


def test_metric_and_year() -> None:
    spec = engine.translate("Monthly revenue in 2024")
    assert spec is not None
    assert spec.metric == "revenue" and spec.dimension == "month" and spec.year == "2024"


def test_units_metric() -> None:
    spec = engine.translate("Units sold by category")
    assert spec is not None
    assert spec.metric == "units" and spec.dimension == "category"


def test_abstains_on_gibberish() -> None:
    assert engine.translate("asdf qwer zxcv") is None
