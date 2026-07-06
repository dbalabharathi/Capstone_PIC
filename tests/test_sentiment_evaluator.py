"""
Unit tests for the sentiment evaluator (offline).
"""
import pytest
from evaluation.sentiment_evaluator import evaluate_case, _themes_covered
from evaluation.metrics import MetricName, THRESHOLDS


def _gt():
    return {
        "sentiment_score_min": 0.60,
        "sentiment_score_max": 0.80,
        "must_include_positive": ["night vision", "quality"],
        "must_include_negative": ["app", "price"],
    }


def test_passing_case():
    pred = {
        "sentiment_score": 0.72,
        "positive_themes": ["Great night vision", "Excellent quality"],
        "negative_themes": ["App is slow", "Expensive price"],
    }
    result = evaluate_case(pred, _gt())
    assert result["passed"] is True
    assert result["score_ok"] is True


def test_score_out_of_range_fails():
    pred = {
        "sentiment_score": 0.90,  # above max
        "positive_themes": ["Great night vision", "Excellent quality"],
        "negative_themes": ["App is slow", "price"],
    }
    result = evaluate_case(pred, _gt())
    assert result["score_ok"] is False
    assert result["passed"] is False


def test_missing_theme_coverage_fails():
    pred = {
        "sentiment_score": 0.70,
        "positive_themes": ["Compact design"],         # none of the expected keywords
        "negative_themes": ["Connectivity problems"],  # "app" or "price" missing
    }
    result = evaluate_case(pred, _gt())
    assert result["positive_coverage_ok"] is False


def test_theme_coverage_partial_ok():
    # 2/2 keywords → 100% ≥ 2/3 → passes
    assert _themes_covered(["night vision", "quality"], ["Amazing night vision", "top quality"]) is True


def test_theme_coverage_one_of_three_fails():
    # 1/3 keywords → 33% < 67% → fails
    assert _themes_covered(["a", "b", "c"], ["only a here"]) is False


def test_threshold_is_90_percent():
    assert THRESHOLDS[MetricName.SENTIMENT_ACCURACY] == 0.90


def test_empty_expected_themes_always_passes():
    assert _themes_covered([], ["anything"]) is True
