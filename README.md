# sales-insights-sql

[![CI](https://github.com/shilpa-angadi/sales-insights-sql/actions/workflows/ci.yml/badge.svg)](https://github.com/shilpa-angadi/sales-insights-sql/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

Natural-language questions answered as **SQL** over a synthetic sales database — the generated
SQL is shown, run, and **graded by whether its results match hand-written gold SQL**. It is a
deterministic, schema-grounded engine (no LLM, no keys), so it is reproducible and its limits are
honest: a phrasing it cannot map returns an abstention, not a wrong guess.

## Demo

<img src="assets/demo.svg" alt="sales-insights-sql demo" width="720">

```console
$ uv run salesql ask "top 5 products by revenue"
SQL: SELECT p.name AS product, SUM(oi.quantity * p.unit_price) AS revenue FROM order_items oi JOIN orders o ON o.id = oi.order_id JOIN products p ON p.id = oi.product_id JOIN customers c ON c.id = o.customer_id GROUP BY p.name ORDER BY revenue DESC LIMIT 5
  Product 020 | 142905.88
  Product 022 | 137514.60
  Product 010 | 136389.22
  Product 011 | 127129.28
  Product 013 | 125615.00
```

Plain English turned into schema-grounded SQL, then executed on the seeded database.


## The database

A seeded SQLite generator (`salesql.data`) builds a classic star-ish schema — `customers`,
`products`, `orders`, `order_items` — with 60 customers, 24 products and 1,200 orders over 2023–2024.
No external data, no network, no keys.

## The engine

`RuleEngine` parses a question into a small `QuerySpec` (metric · grouping dimension · filters ·
ordering · limit) and compiles it to SQL over the fixed schema. It understands:

- **metrics:** revenue, units, orders, average order value
- **dimensions:** by region / category / product / month (incl. "top N <dimension>")
- **filters:** a region or category name, and a 4-digit year

The `Engine` protocol means an LLM translator could be dropped in behind the same interface; the
shipped and **evaluated** engine is the deterministic rule-based one.

## How it is measured

Execution accuracy on a **held-out** question set (`salesql.evalset`): each question has independently
written gold SQL; the engine's SQL and the gold SQL both run against the same database and their
**result sets** are compared (order-insensitive, floats rounded). An abstention or a wrong/broken
query both count as misses.

| metric | value |
|--------|-------|
| questions (held-out) | 20 |
| execution accuracy | **0.900 (18/20)** |
| abstentions | 0 |

> Small set (n=20) — treat the figure as indicative, not a leaderboard number. The two misses are
> documented below, not hidden.

The CI gate (`salesql eval --check`) fails below **0.75 accuracy** — set beneath the measured 0.90 so
it catches a parser regression without being tuned to pass.

## Run it

No keys, no setup beyond `uv sync`.

```bash
uv sync
uv run salesql ask "top 5 products by revenue"   # prints the SQL and the answer
uv run salesql eval                               # per-question results + accuracy
uv run salesql eval --check                       # the CI gate
uv run salesql schema                             # metrics + dimensions understood
```

## What does not work (the two misses, written down)

1. **Superlative singular — "Which region had the most sales?"** The engine groups by region and
   orders descending, but does not infer the implicit `LIMIT 1`, so it returns all regions instead of
   the one. "top 1 region by revenue" works.
2. **Relative time — "best-selling products last year".** "last year" is not resolved to a concrete
   year, and "best-selling" is not mapped to units, so the engine answers by all-time revenue instead
   of last year's units. Absolute years ("in 2024") and explicit metrics work.

Both are parser-coverage gaps, not SQL bugs — the kind of thing an LLM translator behind the same
`Engine` interface would pick up, at the cost of keys and non-determinism.

## Cost and latency

No model API is called. Parsing + SQL building + execution for a question is sub-millisecond on the
in-memory database; the whole 20-question eval runs in well under a second (see CI).
