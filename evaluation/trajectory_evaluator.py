"""
Trajectory evaluator — validates agent tool-call sequences using OTel spans.

Each PIC agent must call its tools in a specific order (fetch/lookup before save, etc.).
This evaluator checks finished OTel spans against those expected trajectories and reports
any ordering violations.

Expected trajectories (subsequence — intermediate calls are allowed):
  launch_agent:     fetch_url → save_product → gcs_write
  spec_agent:       fetch_url → save_spec → gcs_write
  review_agent:     fetch_url → save_report → gcs_write
  comparison_agent: get_spec → save_report → gcs_write
  report_agent:     save_report → gcs_write
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from evaluation.metrics import MetricName, MetricResult, make_result

EXPECTED_TRAJECTORIES: dict[str, list[str]] = {
    "launch_agent":     ["tool.fetch_url", "tool.save_product", "tool.gcs_write"],
    "spec_agent":       ["tool.fetch_url", "tool.save_spec", "tool.gcs_write"],
    "review_agent":     ["tool.fetch_url", "tool.save_report", "tool.gcs_write"],
    "comparison_agent": ["tool.get_spec", "tool.save_report", "tool.gcs_write"],
    "report_agent":     ["tool.save_report", "tool.gcs_write"],
}


@dataclass
class TrajectoryResult:
    agent: str
    observed: list[str]
    expected: list[str]
    passed: bool
    violations: list[str] = field(default_factory=list)


def _is_subsequence(expected: list[str], observed: list[str]) -> bool:
    """Return True when every element of `expected` appears in `observed` in order."""
    it = iter(observed)
    return all(step in it for step in expected)


def evaluate_trajectory(agent_name: str, span_names: list[str]) -> TrajectoryResult:
    """
    Validate that an agent's tool-call sequence satisfies the expected trajectory.

    Args:
        agent_name: e.g. "spec_agent"
        span_names: Ordered list of OTel span names recorded during the agent's run,
                    e.g. ["tool.fetch_url", "tool.save_spec", "tool.gcs_write"]

    Returns:
        TrajectoryResult with pass/fail and a list of violation messages.
    """
    expected = EXPECTED_TRAJECTORIES.get(agent_name, [])

    if not expected:
        return TrajectoryResult(
            agent=agent_name, observed=span_names, expected=[],
            passed=True, violations=[f"No trajectory defined for '{agent_name}' — skipped"],
        )

    violations: list[str] = []

    # Check that expected steps appear as an in-order subsequence
    if not _is_subsequence(expected, span_names):
        missing_or_ooo = [s for s in expected if s not in span_names]
        violations.append(
            f"Expected trajectory not satisfied. "
            f"Missing or out-of-order steps: {missing_or_ooo or expected}"
        )

    return TrajectoryResult(
        agent=agent_name,
        observed=span_names,
        expected=expected,
        passed=len(violations) == 0,
        violations=violations,
    )


def spans_to_traces(finished_spans: list) -> list[dict[str, Any]]:
    """
    Convert a list of finished OTel spans (from InMemorySpanExporter) into
    the { agent, spans } dicts expected by run().

    Groups spans by the "agent" attribute set by @traced_tool via
    tools.tracing.set_agent_context(). Spans without an "agent" attribute
    (or with the default "pipeline" value) are grouped under "pipeline",
    which has no expected trajectory and is skipped by evaluate_trajectory().

    To make trajectory evaluation work, call set_agent_context(agent_name)
    before each sub-agent executes its tools. Example:

        from tools.tracing import set_agent_context
        set_agent_context("spec_agent")
        # ... dispatch to spec_agent ...
    """
    from collections import defaultdict
    groups: dict[str, list[str]] = defaultdict(list)

    for span in finished_spans:
        name = span.name
        if not name.startswith("tool."):
            continue
        agent = (span.attributes or {}).get("agent", "pipeline")
        groups[agent].append(name)

    return [{"agent": agent, "spans": spans} for agent, spans in groups.items()]


def run(
    traces: list[dict[str, Any]] | None = None,
    finished_spans: list | None = None,
) -> MetricResult:
    """
    Run trajectory evaluation.

    Args:
        traces:         List of dicts: { "agent": str, "spans": list[str] }.
                        Provide either this or finished_spans, not both.
        finished_spans: Raw finished spans from InMemorySpanExporter.get_finished_spans().
                        Converted to traces automatically.

    Returns:
        MetricResult for TRAJECTORY_COMPLIANCE.
    """
    if finished_spans is not None:
        traces = spans_to_traces(finished_spans)

    if not traces:
        return make_result(
            MetricName.TRAJECTORY_COMPLIANCE,
            1.0,
            {
                "note": (
                    "No traces provided — pass by default. "
                    "Run after a live pipeline execution with OTel enabled."
                )
            },
        )

    results = [evaluate_trajectory(t["agent"], t["spans"]) for t in traces]
    passed_count = sum(1 for r in results if r.passed)
    compliance_rate = passed_count / len(results) if results else 1.0

    return make_result(
        MetricName.TRAJECTORY_COMPLIANCE,
        compliance_rate,
        details={
            "agents_evaluated": len(results),
            "passed": passed_count,
            "failed": len(results) - passed_count,
            "results": [
                {
                    "agent": r.agent,
                    "passed": r.passed,
                    "violations": r.violations,
                    "observed": r.observed,
                    "expected": r.expected,
                }
                for r in results
            ],
        },
    )
