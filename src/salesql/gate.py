"""The eval gate: execution accuracy on the held-out set must stay above a floor.

The floor is set below the measured accuracy so it catches a regression in the
parser without being tuned to pass. The engine is allowed to abstain, but an
abstention counts as a miss here — the gate rewards correct SQL, not caution.
"""

from __future__ import annotations

from dataclasses import dataclass

from salesql.evaluate import EvalReport

MIN_EXECUTION_ACCURACY = 0.75


@dataclass(frozen=True)
class GateResult:
    passed: bool
    accuracy: float
    reason: str


def check_gate(report: EvalReport, *, floor: float = MIN_EXECUTION_ACCURACY) -> GateResult:
    passed = report.accuracy >= floor
    reason = (
        f"execution accuracy {report.accuracy:.3f} "
        f"({report.n_correct}/{report.n}) "
        f"{'>=' if passed else '<'} floor {floor}"
    )
    return GateResult(passed=passed, accuracy=report.accuracy, reason=reason)
