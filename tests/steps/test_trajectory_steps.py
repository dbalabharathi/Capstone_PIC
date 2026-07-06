"""
Step definitions for specs/trajectory.feature
All scenarios run offline — no live agent or GCP calls required.
"""
import pytest
from pytest_bdd import scenarios, given, when, then, parsers

scenarios("../../specs/trajectory.feature")


# ── shared state ──────────────────────────────────────────────────────────────

@pytest.fixture
def ctx():
    return {}


# ── Given ─────────────────────────────────────────────────────────────────────

@given("the trajectory evaluator is available")
def evaluator_available():
    from evaluation import trajectory_evaluator  # noqa


@given(parsers.parse('a spec_agent trace with spans "{spans}"'), target_fixture="ctx")
def spec_agent_trace(spans):
    span_list = [s.strip() for s in spans.split(",")]
    return {"traces": [{"agent": "spec_agent", "spans": span_list}]}


@given(parsers.parse('a review_agent trace with spans "{spans}"'), target_fixture="ctx")
def review_agent_trace(spans):
    span_list = [s.strip() for s in spans.split(",")]
    return {"traces": [{"agent": "review_agent", "spans": span_list}]}


@given(parsers.parse('a launch_agent trace with spans "{spans}"'), target_fixture="ctx")
def launch_agent_trace(spans):
    span_list = [s.strip() for s in spans.split(",")]
    return {"traces": [{"agent": "launch_agent", "spans": span_list}]}


@given("all five agents run with compliant tool-call sequences", target_fixture="ctx")
def all_agents_compliant():
    return {
        "traces": [
            {"agent": "launch_agent",
             "spans": ["tool.fetch_url", "tool.save_product", "tool.gcs_write"]},
            {"agent": "spec_agent",
             "spans": ["tool.fetch_url", "tool.save_spec", "tool.gcs_write"]},
            {"agent": "review_agent",
             "spans": ["tool.fetch_url", "tool.save_report", "tool.gcs_write"]},
            {"agent": "comparison_agent",
             "spans": ["tool.get_spec", "tool.save_report", "tool.gcs_write"]},
            {"agent": "report_agent",
             "spans": ["tool.save_report", "tool.gcs_write"]},
        ]
    }


# ── When ──────────────────────────────────────────────────────────────────────

@when("trajectory compliance is evaluated", target_fixture="ctx")
def evaluate_trajectories(ctx):
    from evaluation.trajectory_evaluator import evaluate_trajectory
    results = {}
    for trace in ctx["traces"]:
        results[trace["agent"]] = evaluate_trajectory(trace["agent"], trace["spans"])
    ctx["results"] = results
    return ctx


# ── Then ──────────────────────────────────────────────────────────────────────

@then("the spec_agent trajectory passes")
def spec_passes(ctx):
    r = ctx["results"]["spec_agent"]
    assert r.passed, f"spec_agent trajectory failed: {r.violations}"


@then("the spec_agent trajectory fails")
def spec_fails(ctx):
    r = ctx["results"]["spec_agent"]
    assert not r.passed, "Expected spec_agent trajectory to fail"


@then("the review_agent trajectory passes")
def review_passes(ctx):
    r = ctx["results"]["review_agent"]
    assert r.passed, f"review_agent trajectory failed: {r.violations}"


@then("the launch_agent trajectory passes")
def launch_passes(ctx):
    r = ctx["results"]["launch_agent"]
    assert r.passed, f"launch_agent trajectory failed: {r.violations}"


@then(parsers.parse('the violation mentions "{keyword}"'))
def violation_mentions(ctx, keyword):
    all_violations = []
    for r in ctx["results"].values():
        all_violations.extend(r.violations)
    combined = " ".join(all_violations).lower()
    assert keyword.lower() in combined, (
        f"Expected '{keyword}' in violations: {all_violations}"
    )


@then(parsers.parse("trajectory compliance is {value:d} percent"))
def compliance_value(ctx, value):
    from evaluation.trajectory_evaluator import run
    metric = run(traces=list(ctx["traces"]))
    assert metric.value >= value / 100, (
        f"Trajectory compliance {metric.value:.0%} < {value}%"
    )
