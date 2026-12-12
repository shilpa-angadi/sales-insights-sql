"""Command line: ask a question, run the eval, or inspect the schema."""

from __future__ import annotations

import sys

import typer

from salesql.data import in_memory
from salesql.engine import RuleEngine
from salesql.evaluate import evaluate
from salesql.gate import check_gate
from salesql.query import DIMENSIONS, METRICS

app = typer.Typer(add_completion=False, help="Natural-language questions over a synthetic sales database.")


@app.callback()
def main() -> None:
    """Natural-language -> SQL over a synthetic sales database."""


@app.command()
def ask(question: str, show_sql: bool = True) -> None:
    """Answer one question: print the SQL and the result."""
    engine = RuleEngine()
    sql = engine.to_sql(question)
    if sql is None:
        typer.echo("I could not map that question to the sales schema (abstained).")
        raise typer.Exit(code=1)
    if show_sql:
        typer.echo(f"SQL: {sql}")
    conn = in_memory()
    for row in conn.execute(sql).fetchall():
        typer.echo("  " + " | ".join(_fmt(v) for v in row))
    conn.close()


@app.command()
def eval(check: bool = False) -> None:
    """Measure execution accuracy on the held-out question set."""
    report = evaluate()
    for r in report.results:
        mark = "ok  " if r.correct else ("abst" if r.abstained else "MISS")
        typer.echo(f"[{mark}] {r.question}")
    typer.echo(f"\naccuracy {report.accuracy:.3f}  ({report.n_correct}/{report.n}, abstained {report.n_abstained})")
    if check:
        gate = check_gate(report)
        typer.echo(f"GATE: {'PASS' if gate.passed else 'FAIL'} — {gate.reason}")
        if not gate.passed:
            sys.exit(1)


@app.command()
def schema() -> None:
    """List the metrics and dimensions the engine understands."""
    typer.echo("metrics:    " + ", ".join(METRICS))
    typer.echo("dimensions: " + ", ".join(DIMENSIONS))


def _fmt(v: object) -> str:
    return f"{v:.2f}" if isinstance(v, float) else str(v)


if __name__ == "__main__":
    app()
