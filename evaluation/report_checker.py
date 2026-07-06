"""
Report completeness checker — SRS §12: 100% completeness.

A report is COMPLETE when:
  1. All required top-level JSON keys are present.
  2. No required key holds an empty value (empty string, empty list, null).
  3. The Markdown version contains all required section headings.
  4. recommendations has at least 1 entry.
  5. sentiment.score is a float in [0, 1].
"""
from __future__ import annotations

import json
from typing import Any

from evaluation.metrics import MetricName, MetricResult, make_result

REQUIRED_JSON_KEYS = {
    "product_name",
    "executive_summary",
    "specifications",
    "sentiment",
    "competitive_position",
    "recommendations",
}

REQUIRED_SENTIMENT_KEYS = {"score", "positive_themes", "negative_themes", "top_complaints"}

REQUIRED_MD_HEADINGS = [
    "Executive Summary",
    "Specifications",
    "Sentiment",
    "Recommendations",
]


def _is_empty(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, (list, dict)):
        return len(value) == 0
    return False


def check_json(report_json: dict) -> dict[str, Any]:
    """
    Validate the JSON section of an executive report.

    Returns:
        { passed, issues: list[str] }
    """
    issues: list[str] = []

    # 1. Required keys present
    missing_keys = REQUIRED_JSON_KEYS - set(report_json.keys())
    if missing_keys:
        issues.append(f"Missing keys: {sorted(missing_keys)}")

    # 2. No empty required values (competitive_position may be null — that is allowed)
    for key in REQUIRED_JSON_KEYS - {"competitive_position"}:
        if key in report_json and _is_empty(report_json[key]):
            issues.append(f"Empty value for required key: '{key}'")

    # 3. Sentiment sub-structure
    sentiment = report_json.get("sentiment", {}) or {}
    missing_sentiment = REQUIRED_SENTIMENT_KEYS - set(sentiment.keys())
    if missing_sentiment:
        issues.append(f"Sentiment missing keys: {sorted(missing_sentiment)}")
    score = sentiment.get("score")
    # Explicitly reject booleans: bool is a subclass of int so isinstance(True, (int, float))
    # is True, but a boolean is not a valid sentiment score.
    if score is None or isinstance(score, bool) or not (
        isinstance(score, (int, float)) and 0.0 <= float(score) <= 1.0
    ):
        issues.append(f"sentiment.score must be a float in [0,1], got: {score!r}")

    # 4. Recommendations
    recs = report_json.get("recommendations", []) or []
    if len(recs) < 1:
        issues.append("recommendations must have at least 1 entry")

    return {"passed": len(issues) == 0, "issues": issues}


def check_markdown(markdown: str) -> dict[str, Any]:
    """
    Validate the Markdown section of an executive report.

    Returns:
        { passed, issues: list[str] }
    """
    issues: list[str] = []
    lowered = markdown.lower()

    for heading in REQUIRED_MD_HEADINGS:
        if heading.lower() not in lowered:
            issues.append(f"Missing section heading: '{heading}'")

    if len(markdown.strip()) < 200:
        issues.append("Markdown report suspiciously short (< 200 chars)")

    return {"passed": len(issues) == 0, "issues": issues}


def _normalize_report_shape(report: dict) -> dict:
    """
    Accept both shapes:
      - skill output: {"markdown": str, "report_json": dict}
      - a single already-merged live-Firestore pair (see _merge_live_docs)
    Returns a dict guaranteed to have "markdown" and "report_json" keys.
    """
    if "report_json" in report or "markdown" in report:
        return report
    return {"markdown": "", "report_json": {}}


def _merge_live_docs(reports: list[dict]) -> list[dict]:
    """
    Merge live Firestore report docs into skill-output shape before evaluation.

    A single executive report is stored as TWO separate Firestore docs sharing
    the same (product_id, report_type) — one {content: markdown, format: "markdown"}
    and one {content: json_str, format: "json"}. Evaluating either one alone always
    fails (the markdown doc has no report_json, the json doc has no markdown), so
    live docs must be paired up by (product_id, report_type) first. Dicts already
    in skill-output shape ({"markdown"/"report_json"} present) pass through as-is.
    """
    passthrough: list[dict] = []
    groups: dict[tuple, dict] = {}
    for report in reports:
        if "report_json" in report or "markdown" in report:
            passthrough.append(report)
            continue
        key = (report.get("product_id"), report.get("report_type"))
        merged = groups.setdefault(key, {"markdown": "", "report_json": {}})
        content = report.get("content", "")
        if report.get("format") == "json":
            try:
                merged["report_json"] = json.loads(content)
            except Exception:
                merged["report_json"] = {}
        else:
            merged["markdown"] = content
    return passthrough + list(groups.values())


def evaluate_report(report: dict) -> dict[str, Any]:
    """
    Evaluate completeness of a single report dict.

    Accepts skill-output shape ({markdown, report_json}) directly. Live Firestore
    docs must be merged first via _merge_live_docs (done automatically by run()
    for a list of reports, since a single live doc is always incomplete on its own).

    Returns:
        { passed, json_check, markdown_check }
    """
    report = _normalize_report_shape(report)
    json_check = check_json(report.get("report_json", {}))
    markdown_check = check_markdown(report.get("markdown", ""))
    passed = json_check["passed"] and markdown_check["passed"]
    return {"passed": passed, "json_check": json_check, "markdown_check": markdown_check}


def run(reports: list[dict]) -> MetricResult:
    """
    Check completeness across a list of generated reports.

    Args:
        reports: List of report dicts, either skill-output shape (each with
                 'markdown' and 'report_json') or live Firestore docs (each
                 with 'content'/'format'/'product_id'/'report_type') — the two
                 docs for one report's markdown and JSON formats are merged
                 automatically before evaluation.

    Returns:
        MetricResult for REPORT_COMPLETENESS.
    """
    if not reports:
        return make_result(MetricName.REPORT_COMPLETENESS, 0.0, {"error": "No reports provided"})

    reports = _merge_live_docs(reports)

    passing = 0
    case_details: list[dict] = []

    for i, report in enumerate(reports):
        result = evaluate_report(report)
        result["index"] = i
        case_details.append(result)
        if result["passed"]:
            passing += 1

    completeness = passing / len(reports)

    return make_result(
        MetricName.REPORT_COMPLETENESS,
        completeness,
        details={"total": len(reports), "passing": passing, "cases": case_details},
    )
