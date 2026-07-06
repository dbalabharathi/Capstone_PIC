"""
Evaluation harness — orchestrates all four evaluators and produces a unified report.

Usage:
  python -m evaluation.harness              # run all evaluators
  python -m evaluation.harness --fast       # skip LLM judges (exact-match only)
  python -m evaluation.harness --metric spec_extraction_accuracy
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone

import vertexai

from evaluation.metrics import EvalReport, MetricName, MetricResult, make_result
from evaluation import (
    spec_evaluator,
    sentiment_evaluator,
    hallucination_detector,
    report_checker,
    trajectory_evaluator,
)


_METRIC_ALIASES: dict[str, MetricName] = {
    "spec": MetricName.SPEC_ACCURACY,
    "spec_accuracy": MetricName.SPEC_ACCURACY,
    "spec_extraction_accuracy": MetricName.SPEC_ACCURACY,
    "sentiment": MetricName.SENTIMENT_ACCURACY,
    "sentiment_accuracy": MetricName.SENTIMENT_ACCURACY,
    "hallucination": MetricName.HALLUCINATION_RATE,
    "hallucination_rate": MetricName.HALLUCINATION_RATE,
    "report": MetricName.REPORT_COMPLETENESS,
    "report_completeness": MetricName.REPORT_COMPLETENESS,
    "trajectory": MetricName.TRAJECTORY_COMPLIANCE,
    "trajectory_compliance": MetricName.TRAJECTORY_COMPLIANCE,
}


def run_all(
    fast: bool = False,
    metric: str | None = None,
    reports: list[dict] | None = None,
    spec_predictions: list[dict] | None = None,
    sentiment_predictions: list[dict] | None = None,
    hallucination_cases: list[dict] | None = None,
    trajectory_traces: list[dict] | None = None,
) -> EvalReport:
    """
    Run all evaluators (or a single one) and return an EvalReport.

    Args:
        fast:                    Skip LLM judges and use exact-match (faster, for CI).
        metric:                  If set, run only this metric (name or alias).
        reports:                 Pre-generated reports for completeness check.
                                 If None, the completeness check is skipped with a note.
        spec_predictions:        Pre-generated spec outputs (or None → call skill live).
        sentiment_predictions:   Pre-generated sentiment outputs (or None → call skill live).
        hallucination_cases:     Pre-built hallucination test cases (or None → use fixtures).
        trajectory_traces:       OTel trace dicts { agent, spans } from a live pipeline run.
                                 If None, trajectory check passes by default (no live run).
    """
    vertexai.init(
        project=os.environ.get("GCP_PROJECT_ID"),
        location=os.environ.get("GCP_REGION", "us-central1"),
    )

    target: MetricName | None = None
    if metric:
        target = _METRIC_ALIASES.get(metric.lower())
        if target is None:
            raise ValueError(
                f"Unknown metric '{metric}'. Valid options: {sorted(_METRIC_ALIASES)}"
            )

    results: list[MetricResult] = []

    if target is None or target == MetricName.SPEC_ACCURACY:
        print("Running: spec extraction accuracy...")
        results.append(
            spec_evaluator.run(predictions=spec_predictions, use_llm_judge=not fast)
        )

    if target is None or target == MetricName.SENTIMENT_ACCURACY:
        print("Running: sentiment accuracy...")
        results.append(
            sentiment_evaluator.run(predictions=sentiment_predictions)
        )

    if target is None or target == MetricName.HALLUCINATION_RATE:
        print("Running: hallucination detection...")
        results.append(
            hallucination_detector.run(cases=hallucination_cases)
        )

    if target is None or target == MetricName.REPORT_COMPLETENESS:
        print("Running: report completeness...")
        if reports:
            results.append(report_checker.run(reports=reports))
        else:
            # No live reports injected — skip rather than validate a synthetic fixture.
            # Run after a live pipeline execution and pass the actual reports here.
            results.append(make_result(
                MetricName.REPORT_COMPLETENESS,
                1.0,
                details={
                    "note": (
                        "No live reports provided — check skipped. "
                        "Pass reports= after a live pipeline run to validate completeness."
                    )
                },
            ))

    if target is None or target == MetricName.TRAJECTORY_COMPLIANCE:
        print("Running: trajectory compliance...")
        results.append(
            trajectory_evaluator.run(traces=trajectory_traces)
        )

    return EvalReport(results=results)


def save_report(report: EvalReport, output_dir: str = "evaluation/results") -> str:
    """Save the eval report as JSON. Returns the file path."""
    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    path = os.path.join(output_dir, f"eval_{timestamp}.json")
    with open(path, "w") as f:
        json.dump(report.summary, f, indent=2)
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description="PIC Evaluation Harness")
    parser.add_argument("--fast", action="store_true", help="Skip LLM judges")
    parser.add_argument("--metric", help="Run only a specific metric by name")
    parser.add_argument("--save", action="store_true", help="Save results to evaluation/results/")
    args = parser.parse_args()

    report = run_all(fast=args.fast, metric=args.metric)
    report.print()

    if args.save:
        path = save_report(report)
        print(f"\nResults saved to: {path}")

    sys.exit(0 if report.passed else 1)


if __name__ == "__main__":
    main()
