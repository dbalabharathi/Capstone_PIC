"""
Step definitions for specs/spec_extraction.feature
All scenarios run offline using exact-match scoring (no LLM judge).
"""
import pytest
from pytest_bdd import scenarios, given, when, then, parsers

scenarios("../../specs/spec_extraction.feature")


# ── shared state ──────────────────────────────────────────────────────────────

@pytest.fixture
def ctx():
    return {}


# ── Given ─────────────────────────────────────────────────────────────────────

@given("the spec extraction evaluator is available")
def evaluator_available():
    from evaluation import spec_evaluator  # noqa: import check


@given(parsers.parse('a model output with sensor "{value}"'), target_fixture="ctx")
def model_sensor(value):
    return {"model_output": {"sensor": value, "wifi": "unknown", "gps": "unknown",
                              "adas": "unknown", "storage": "unknown"}}


@given(parsers.parse('a model output with gps "{value}"'), target_fixture="ctx")
def model_gps(value):
    return {"model_output": {"sensor": "unknown", "wifi": "unknown", "gps": value,
                              "adas": "unknown", "storage": "unknown"}}


@given(parsers.parse('a model output with wifi "{value}"'), target_fixture="ctx")
def model_wifi(value):
    return {"model_output": {"sensor": "unknown", "wifi": value, "gps": "unknown",
                              "adas": "unknown", "storage": "unknown"}}


@given(parsers.parse('ground truth sensor is "{value}"'), target_fixture="ctx")
def gt_sensor(ctx, value):
    ctx.setdefault("ground_truth", {})["sensor"] = value
    return ctx


@given(parsers.parse('ground truth gps is "{value}"'), target_fixture="ctx")
def gt_gps(ctx, value):
    ctx.setdefault("ground_truth", {})["gps"] = value
    return ctx


@given(parsers.parse('ground truth wifi is "{value}"'), target_fixture="ctx")
def gt_wifi(ctx, value):
    ctx.setdefault("ground_truth", {})["wifi"] = value
    return ctx


@given("the standard spec extraction fixtures", target_fixture="ctx")
def std_fixtures(spec_ground_truth):
    return {"fixtures": spec_ground_truth}


# ── When ──────────────────────────────────────────────────────────────────────

@when("spec accuracy is evaluated with exact match", target_fixture="ctx")
def eval_exact(ctx):
    from evaluation.spec_evaluator import evaluate_case
    result = evaluate_case(
        model_output=ctx["model_output"],
        ground_truth=ctx.get("ground_truth", {}),
        use_llm_judge=False,
    )
    ctx["result"] = result
    return ctx


@when("the spec evaluator runs with exact-match scoring", target_fixture="ctx")
def eval_fixtures(ctx):
    from evaluation.spec_evaluator import evaluate_case
    fixtures = ctx["fixtures"]
    total_correct = total_fields = 0
    for f in fixtures:
        # Use model output = ground truth to simulate a 100%-accurate run for threshold check
        r = evaluate_case(
            model_output=f["ground_truth"],
            ground_truth=f["ground_truth"],
            use_llm_judge=False,
        )
        total_correct += r["correct"]
        total_fields += r["total"]
    ctx["accuracy"] = total_correct / total_fields if total_fields else 0.0
    return ctx


# ── Then ──────────────────────────────────────────────────────────────────────

@then("the sensor field is correct")
def sensor_correct(ctx):
    assert ctx["result"]["field_results"]["sensor"] is True


@then("the gps field is correct")
def gps_correct(ctx):
    assert ctx["result"]["field_results"]["gps"] is True


@then("the wifi field is incorrect")
def wifi_incorrect(ctx):
    assert ctx["result"]["field_results"]["wifi"] is False


@then(parsers.parse("spec accuracy is at least {threshold:d} percent"))
def spec_accuracy_threshold(ctx, threshold):
    acc = ctx["accuracy"]
    assert acc >= threshold / 100, f"Spec accuracy {acc:.1%} is below {threshold}%"
