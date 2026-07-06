"""
Step definitions for specs/hallucination.feature
All scenarios run offline — _is_grounded is mocked, no Gemini call made.

Uses a shared mutable ctx fixture so multiple Given steps can build
state incrementally without pytest-bdd fixture-chaining conflicts.
"""
import pytest
from pytest_bdd import scenarios, given, when, then, parsers
from unittest.mock import patch

scenarios("../../specs/hallucination.feature")

SPEC_FIELDS = ["sensor", "wifi", "gps", "adas", "storage"]

_UNKNOWN_OUT = {f: "unknown" for f in SPEC_FIELDS}


# ── shared mutable state ───────────────────────────────────────────────────────

@pytest.fixture
def ctx():
    return {"model_output": dict(_UNKNOWN_OUT), "source_text": ""}


# ── Given ─────────────────────────────────────────────────────────────────────

@given("the hallucination detector is available")
def hallucination_detector_available():
    from evaluation import hallucination_detector  # noqa — import check only


@given(parsers.re(r'a model output with sensor "(?P<value>[^"]*)"$'))
def model_output_sensor(ctx, value):
    ctx["model_output"] = {**_UNKNOWN_OUT, "sensor": value}


@given(parsers.re(r'a model output with gps "(?P<value>[^"]*)"$'))
def model_output_gps(ctx, value):
    ctx["model_output"] = {**_UNKNOWN_OUT, "gps": value}


@given(parsers.re(r'a model output with sensor "(?P<sensor>[^"]*)" and gps "(?P<gps>[^"]*)"$'))
def model_output_sensor_and_gps(ctx, sensor, gps):
    ctx["model_output"] = {**_UNKNOWN_OUT, "sensor": sensor, "gps": gps}


@given(parsers.parse('source text "{text}"'))
def source_text(ctx, text):
    ctx["source_text"] = text


@given("the standard hallucination fixtures")
def std_hallucination_fixtures(ctx, hallucination_fixtures):
    ctx["fixtures"] = hallucination_fixtures


# ── When ──────────────────────────────────────────────────────────────────────

@when("hallucination detection runs offline")
def run_offline(ctx):
    from evaluation.hallucination_detector import evaluate_case

    source = ctx["source_text"]
    model_output = ctx["model_output"]

    def offline_grounded(src, field, value):
        return value.lower() in src.lower()

    with patch("evaluation.hallucination_detector._is_grounded", side_effect=offline_grounded):
        ctx["result"] = evaluate_case(source_text=source, model_output=model_output)


@when("hallucination detection runs against fixtures")
def run_against_fixtures(ctx, hallucination_fixtures):
    from evaluation.hallucination_detector import evaluate_case

    total_asserted = 0
    total_hallucinated = 0
    case_results = []

    def offline_grounded(src, field, value):
        return value.lower() in src.lower()

    with patch("evaluation.hallucination_detector._is_grounded", side_effect=offline_grounded):
        for case in hallucination_fixtures:
            r = evaluate_case(
                source_text=case["source_text"],
                model_output=case["model_output"],
                expected_hallucinated=case["expected_hallucinated_fields"],
            )
            case_results.append({
                "id": case["id"],
                "expected": case["expected_hallucinated_fields"],
                **r,
            })
            total_asserted += r["total_asserted"]
            total_hallucinated += r["hallucination_count"]

    ctx["case_results"] = case_results
    ctx["overall_rate"] = total_hallucinated / total_asserted if total_asserted else 0.0


# ── Then ──────────────────────────────────────────────────────────────────────

@then(parsers.parse("the {field} field verdict is {verdict}"))
def field_verdict(ctx, field, verdict):
    verdicts = ctx["result"]["field_verdicts"]
    assert verdicts.get(field) == verdict, (
        f"Expected {field} to be {verdict}, got {verdicts.get(field)!r}. "
        f"Full verdicts: {verdicts}"
    )


@then(parsers.parse("the hallucination count is {count:d}"))
def hallucination_count(ctx, count):
    actual = ctx["result"]["hallucination_count"]
    assert actual == count, f"Expected {count} hallucinations, got {actual}"


@then(parsers.parse("the overall hallucination rate is below {threshold:d} percent"))
def overall_rate(ctx, threshold):
    rate = ctx["overall_rate"]
    assert rate < threshold / 100, (
        f"Hallucination rate {rate:.1%} is not below {threshold}%"
    )


@then("the expected hallucinated fields are correctly flagged")
def expected_fields_correctly_flagged(ctx):
    mismatches = [
        {"case": c["id"], "expected": c["expected"], "got": c["hallucinated_fields"]}
        for c in ctx["case_results"]
        if not c["matches_expected"]
    ]
    assert not mismatches, f"Fixture cases with mismatched hallucination flags: {mismatches}"
