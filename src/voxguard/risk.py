"""Risk scoring. The call score is the worst single finding, so findings can only raise it."""
from __future__ import annotations

from .models import Severity, Status, Violation


def score(violations: list[Violation], scores: dict[str, int]) -> tuple[int, str, Status]:
    if not violations:
        return 0, "NONE", Status.PASSED
    worst = max(violations, key=lambda v: list(Severity.__members__).index(v.severity))
    level = Severity(worst.severity)
    # Machine-learning-only or low-grade findings go to a human instead of failing outright.
    hard = any(v.source != "ML" and v.severity in ("HIGH", "CRITICAL") for v in violations)
    return scores[level.value], level.value, Status.FAILED if hard else Status.NEEDS_REVIEW
