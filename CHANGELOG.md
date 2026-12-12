# Changelog

2026-12-12 | initial build | deterministic schema-grounded NL→SQL over a seeded synthetic sales DB (SQLite). RuleEngine parses metric/dimension/filter/order/limit; execution-accuracy eval vs hand-written gold SQL on a held-out set (n=20) compared by result set; CI gate at 0.75. Measured accuracy 0.900 (18/20), two documented failure modes (superlative-singular, relative-time). CI: lint / test (3.12+3.13) / eval gate / attribution / secrets.
