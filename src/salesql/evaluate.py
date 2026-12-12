"""Execution accuracy: does the engine's SQL return the same rows as the gold SQL?

Correctness is judged by *results*, not SQL text: both queries run against the
same synthetic database and their result sets are compared order-insensitively
(floats rounded). An abstention (the engine returns no SQL) and a wrong or broken
query both count as misses. All numbers are on the held-out eval set.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from salesql.data import in_memory
from salesql.engine import Engine, RuleEngine
from salesql.evalset import EVAL_CASES


@dataclass(frozen=True)
class CaseResult:
    question: str
    correct: bool
    abstained: bool
    engine_sql: str | None
    error: str | None


@dataclass(frozen=True)
class EvalReport:
    n: int
    n_correct: int
    n_abstained: int
    results: tuple[CaseResult, ...]

    @property
    def accuracy(self) -> float:
        return self.n_correct / self.n if self.n else 0.0


def _rows(conn: sqlite3.Connection, sql: str) -> list[tuple[object, ...]]:
    cur = conn.execute(sql)
    out = []
    for row in cur.fetchall():
        out.append(tuple(round(v, 6) if isinstance(v, float) else v for v in row))
    return out


def _same(a: list[tuple[object, ...]], b: list[tuple[object, ...]]) -> bool:
    return sorted(a, key=str) == sorted(b, key=str)


def evaluate(engine: Engine | None = None, *, seed: int = 0) -> EvalReport:
    engine = engine or RuleEngine()
    conn = in_memory(seed=seed)
    results: list[CaseResult] = []
    for case in EVAL_CASES:
        spec_sql = _safe_to_sql(engine, case.question)
        if spec_sql is None:
            results.append(CaseResult(case.question, correct=False, abstained=True, engine_sql=None, error=None))
            continue
        try:
            got = _rows(conn, spec_sql)
            gold = _rows(conn, case.gold_sql)
            correct = _same(got, gold)
            results.append(CaseResult(case.question, correct=correct, abstained=False, engine_sql=spec_sql, error=None))
        except sqlite3.Error as exc:
            results.append(
                CaseResult(case.question, correct=False, abstained=False, engine_sql=spec_sql, error=str(exc))
            )
    conn.close()
    return EvalReport(
        n=len(results),
        n_correct=sum(r.correct for r in results),
        n_abstained=sum(r.abstained for r in results),
        results=tuple(results),
    )


def _safe_to_sql(engine: Engine, question: str) -> str | None:
    spec = engine.translate(question)
    if spec is None:
        return None
    from salesql.query import build_sql

    try:
        return build_sql(spec)
    except ValueError:
        return None
