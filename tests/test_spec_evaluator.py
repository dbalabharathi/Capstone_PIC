"""
Unit tests for the spec extraction evaluator (offline — no LLM calls).
"""
import pytest
from evaluation.spec_evaluator import evaluate_case
from evaluation.metrics import MetricName, THRESHOLDS


SPEC_FIELDS = ["sensor", "wifi", "gps", "adas", "storage"]


def test_perfect_match():
    gt = {f: "some_value" for f in SPEC_FIELDS}
    pred = {f: "some_value" for f in SPEC_FIELDS}
    result = evaluate_case(pred, gt, use_llm_judge=False)
    assert result["accuracy"] == 1.0
    assert result["correct"] == 5


def test_all_unknown_match():
    gt = {f: "unknown" for f in SPEC_FIELDS}
    pred = {f: "unknown" for f in SPEC_FIELDS}
    result = evaluate_case(pred, gt, use_llm_judge=False)
    assert result["accuracy"] == 1.0


def test_one_wrong_field():
    gt = {f: "unknown" for f in SPEC_FIELDS}
    pred = {f: "unknown" for f in SPEC_FIELDS}
    pred["sensor"] = "wrong_value"
    result = evaluate_case(pred, gt, use_llm_judge=False)
    assert result["correct"] == 4
    assert result["accuracy"] == pytest.approx(0.8)


def test_all_wrong():
    gt = {f: "value_a" for f in SPEC_FIELDS}
    pred = {f: "value_b" for f in SPEC_FIELDS}
    result = evaluate_case(pred, gt, use_llm_judge=False)
    assert result["accuracy"] == 0.0


def test_threshold_is_95_percent():
    assert THRESHOLDS[MetricName.SPEC_ACCURACY] == 0.95


def test_case_details_contain_all_fields(spec_fixtures):
    fixture = spec_fixtures[0]
    pred = fixture["ground_truth"].copy()  # perfect prediction
    result = evaluate_case(pred, fixture["ground_truth"], use_llm_judge=False)
    assert set(result["field_results"].keys()) == set(SPEC_FIELDS)
