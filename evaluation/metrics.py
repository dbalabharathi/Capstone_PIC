"""
SRS evaluation metrics and pass/fail thresholds.
All thresholds sourced from SRS §12.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class MetricName(str, Enum):
    SPEC_ACCURACY          = "spec_extraction_accuracy"
    SENTIMENT_ACCURACY     = "sentiment_accuracy"
    HALLUCINATION_RATE     = "hallucination_rate"
    REPORT_COMPLETENESS    = "report_completeness"
    TRAJECTORY_COMPLIANCE  = "trajectory_compliance"


# SRS §12 targets
THRESHOLDS: dict[MetricName, float] = {
    MetricName.SPEC_ACCURACY:          0.95,   # ≥95%
    MetricName.SENTIMENT_ACCURACY:     0.90,   # ≥90%
    MetricName.HALLUCINATION_RATE:     0.02,   # <2%
    MetricName.REPORT_COMPLETENESS:    1.00,   # 100%
    MetricName.TRAJECTORY_COMPLIANCE:  1.00,   # 100% — every agent must follow its trajectory
}

# Whether the metric must be ABOVE (True) or BELOW (False) its threshold
HIGHER_IS_BETTER: dict[MetricName, bool] = {
    MetricName.SPEC_ACCURACY:          True,
    MetricName.SENTIMENT_ACCURACY:     True,
    MetricName.HALLUCINATION_RATE:     False,
    MetricName.REPORT_COMPLETENESS:    True,
    MetricName.TRAJECTORY_COMPLIANCE:  True,
}


@dataclass
class MetricResult:
    name: MetricName
    value: float
    threshold: float
    higher_is_better: bool
    details: dict[str, Any] = field(default_factory=dict)

    @property
    def passed(self) -> bool:
        if self.higher_is_better:
            return self.value >= self.threshold
        return self.value < self.threshold

    @property
    def delta(self) -> float:
        """Signed distance from threshold (positive = good, negative = failing)."""
        if self.higher_is_better:
            return self.value - self.threshold
        return self.threshold - self.value

    def __str__(self) -> str:
        sign = "≥" if self.higher_is_better else "<"
        status = "PASS" if self.passed else "FAIL"
        return (
            f"[{status}] {self.name.value}: "
            f"{self.value:.1%} (target {sign}{self.threshold:.0%}, "
            f"delta {self.delta:+.1%})"
        )


@dataclass
class EvalReport:
    results: list[MetricResult] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return all(r.passed for r in self.results)

    @property
    def summary(self) -> dict[str, Any]:
        return {
            "overall": "PASS" if self.passed else "FAIL",
            "metrics": [
                {
                    "name": r.name.value,
                    "value": round(r.value, 4),
                    "threshold": r.threshold,
                    "passed": r.passed,
                    "delta": round(r.delta, 4),
                }
                for r in self.results
            ],
        }

    def print(self) -> None:
        print("\n=== PIC Evaluation Report ===")
        for r in self.results:
            print(f"  {r}")
        print(f"\n  Overall: {'PASS ✓' if self.passed else 'FAIL ✗'}")
        print("=" * 30)


def make_result(name: MetricName, value: float, details: dict | None = None) -> MetricResult:
    return MetricResult(
        name=name,
        value=value,
        threshold=THRESHOLDS[name],
        higher_is_better=HIGHER_IS_BETTER[name],
        details=details or {},
    )
