"""Execution-accuracy evaluation and the gate."""

from __future__ import annotations

from salesql.evaluate import EvalReport, _same, evaluate
from salesql.gate import check_gate


def test_result_set_comparison_is_order_insensitive() -> None:
    assert _same([(1, "a"), (2, "b")], [(2, "b"), (1, "a")])
    assert not _same([(1, "a")], [(2, "a")])


def test_measured_accuracy_is_pinned() -> None:
    report = evaluate(seed=0)
    assert report.n == 20
    assert report.n_correct == 18  # 2 documented failures (superlative-singular, relative-time)
    assert abs(report.accuracy - 0.90) < 1e-9


def test_gate_passes_above_floor_and_fails_below() -> None:
    report = EvalReport(n=20, n_correct=18, n_abstained=0, results=())
    assert check_gate(report, floor=0.75).passed
    assert not check_gate(report, floor=0.95).passed
