"""
Sentiment evaluator — SRS §12: accuracy ≥90%.

Scoring logic:
  Per test case:
    1. Score check: model sentiment_score must fall within [min, max] from ground truth.
    2. Theme coverage: at least 2/3 of must_include_positive themes present in positive output.
    3. Theme coverage: at least 2/3 of must_include_negative themes present in negative output.

  A case PASSES if all three checks pass.
  Accuracy = passing_cases / total_cases.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from evaluation.metrics import MetricName, MetricResult, make_result

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "sentiment_ground_truth.json"
THEME_COVERAGE_THRESHOLD = 2 / 3


def _themes_covered(expected_keywords: list[str], produced_themes: list[str]) -> bool:
    """Check that at least 2/3 of expected keywords appear in any produced theme string."""
    if not expected_keywords:
        return True
    produced_text = " ".join(produced_themes).lower()
    hits = sum(1 for kw in expected_keywords if kw.lower() in produced_text)
    return hits / len(expected_keywords) >= THEME_COVERAGE_THRESHOLD


def evaluate_case(prediction: dict, ground_truth: dict) -> dict[str, Any]:
    """
    Score one sentiment result.

    Returns:
        { score_ok, positive_ok, negative_ok, passed, details }
    """
    gt = ground_truth
    score = prediction.get("sentiment_score", -1.0)
    score_ok = gt["sentiment_score_min"] <= score <= gt["sentiment_score_max"]

    positive_ok = _themes_covered(
        gt.get("must_include_positive", []),
        prediction.get("positive_themes", []),
    )
    negative_ok = _themes_covered(
        gt.get("must_include_negative", []),
        prediction.get("negative_themes", []),
    )

    passed = score_ok and positive_ok and negative_ok
    return {
        "score_ok": score_ok,
        "positive_coverage_ok": positive_ok,
        "negative_coverage_ok": negative_ok,
        "passed": passed,
        "sentiment_score": score,
        "expected_range": [gt["sentiment_score_min"], gt["sentiment_score_max"]],
    }


def run(
    predictions: list[dict] | None = None,
) -> MetricResult:
    """
    Run sentiment accuracy evaluation.

    Args:
        predictions: List of review_analysis outputs. If None, the skill is called live.

    Returns:
        MetricResult for SENTIMENT_ACCURACY.
    """
    fixtures = json.loads(FIXTURE_PATH.read_text())

    if predictions is None:
        from skills.review_analysis.skill import run as analyse
        predictions = [
            analyse(product_name=f["product_name"], reviews=f["reviews"])
            for f in fixtures
        ]

    if len(predictions) != len(fixtures):
        raise ValueError(
            f"predictions length ({len(predictions)}) does not match "
            f"fixtures length ({len(fixtures)}). Results would be silently truncated."
        )

    passing = 0
    case_details: list[dict] = []

    for fixture, pred in zip(fixtures, predictions):
        result = evaluate_case(pred, fixture["ground_truth"])
        result["product_name"] = fixture["product_name"]
        case_details.append(result)
        if result["passed"]:
            passing += 1

    accuracy = passing / len(fixtures) if fixtures else 0.0

    return make_result(
        MetricName.SENTIMENT_ACCURACY,
        accuracy,
        details={"total_cases": len(fixtures), "passing": passing, "cases": case_details},
    )
