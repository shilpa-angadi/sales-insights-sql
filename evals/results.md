# Results — execution accuracy on the held-out question set

**Engine:** deterministic rule-based (`salesql.engine.RuleEngine`).
**Data:** seeded synthetic SQLite (60 customers, 24 products, 1,200 orders, 2023–2024).
**Metric:** execution accuracy — engine SQL vs hand-written gold SQL, compared by result set
(order-insensitive, floats rounded). Abstention and wrong/broken SQL both count as misses.
**Measured with** `uv run salesql eval`; deterministic (seeded).

| metric | value |
|--------|-------|
| questions | 20 |
| correct | 18 |
| **execution accuracy** | **0.900** |
| abstentions | 0 |

Small set (n=20): indicative, not a benchmark score.

## Per-category

| group | result |
|-------|--------|
| scalar metrics (total revenue / units / orders / AOV) | 4/4 |
| filters (region / category / year) | 4/4 |
| group-by (region / category / month, incl. AOV-by-region) | 6/6 |
| top/bottom N (products, regions) | 3/3 |
| hard phrasings (superlative-singular, relative-time) | 1/3 |

## The two misses (documented, not hidden)

1. **"Which region had the most sales?"** — groups by region, orders descending, but omits the
   implicit `LIMIT 1`; returns all regions. "top 1 region by revenue" works.
2. **"What were our best-selling products last year?"** — "last year" is not resolved to 2024 and
   "best-selling" is not mapped to units; answers by all-time revenue instead.

## Gate

`salesql eval --check` fails below 0.75 execution accuracy. Floor set below the measured 0.90 to catch
a regression without tuning to the test. Current: **PASS**.

## A note on honesty

The eval set is small and the parser was improved after seeing failures — a real over-fitting risk at
n=20. Mitigations: the one parser change made (bare-noun dimension detection, e.g. "top 3 regions")
is a *general* linguistic pattern, not a per-question patch, and the two genuine failures are kept in
and documented rather than engineered away.
