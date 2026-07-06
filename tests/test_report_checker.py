"""
Unit tests for the report completeness checker (offline).
"""
import pytest
from evaluation.report_checker import check_json, check_markdown, evaluate_report, run
from evaluation.metrics import MetricName, THRESHOLDS


def test_complete_report_passes(sample_report):
    result = evaluate_report(sample_report)
    assert result["passed"] is True
    assert result["json_check"]["issues"] == []
    assert result["markdown_check"]["issues"] == []


def test_missing_key_fails():
    report_json = {
        "product_name": "Test",
        "executive_summary": "Summary",
        "specifications": {"sensor": "X"},
        # "sentiment" missing
        "competitive_position": None,
        "recommendations": ["Do X"],
    }
    result = check_json(report_json)
    assert result["passed"] is False
    assert any("sentiment" in i for i in result["issues"])


def test_empty_recommendations_fails():
    report_json = {
        "product_name": "Test",
        "executive_summary": "Summary",
        "specifications": {"sensor": "X"},
        "sentiment": {"score": 0.7, "positive_themes": ["A"], "negative_themes": ["B"], "top_complaints": ["C"]},
        "competitive_position": None,
        "recommendations": [],   # empty!
    }
    result = check_json(report_json)
    assert result["passed"] is False


def test_invalid_sentiment_score_fails():
    report_json = {
        "product_name": "Test",
        "executive_summary": "Summary",
        "specifications": {"sensor": "X"},
        "sentiment": {"score": 1.5, "positive_themes": ["A"], "negative_themes": ["B"], "top_complaints": ["C"]},
        "competitive_position": None,
        "recommendations": ["Do X"],
    }
    result = check_json(report_json)
    assert result["passed"] is False


def test_missing_markdown_heading_fails():
    md = "# Report\nSome content without the required headings."
    result = check_markdown(md)
    assert result["passed"] is False
    assert len(result["issues"]) > 0


def test_completeness_100_percent_threshold():
    assert THRESHOLDS[MetricName.REPORT_COMPLETENESS] == 1.0


def test_run_with_one_passing_report(sample_report):
    metric = run([sample_report])
    assert metric.passed is True
    assert metric.value == pytest.approx(1.0)


def test_run_with_one_failing_report():
    bad_report = {"markdown": "short", "report_json": {}}
    metric = run([bad_report])
    assert metric.passed is False


def test_run_with_mixed_reports(sample_report):
    bad_report = {"markdown": "short", "report_json": {}}
    metric = run([sample_report, bad_report])
    assert metric.value == pytest.approx(0.5)
    assert metric.passed is False
