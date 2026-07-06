"""
Step definitions for specs/report_generation.feature
All scenarios run offline against in-memory report dicts.
"""
import copy
import pytest
from pytest_bdd import scenarios, given, when, then, parsers

scenarios("../../specs/report_generation.feature")

_BASE_REPORT = {
    "markdown": (
        "# Executive Report — TestCam\n\n"
        "## Executive Summary\n"
        "TestCam delivers solid image quality with dependable storage performance. "
        "Customers rate this product highly, with an overall score of 0.75 out of 1.0.\n\n"
        "## Specifications\n"
        "Sensor: 1/2.7\" CMOS | Storage: MicroSD up to 256 GB\n\n"
        "## Sentiment\n"
        "Score: 0.75 — customers highlight ease of use and image clarity as key strengths.\n\n"
        "## Competitive Position\n"
        "Competitor leads on WiFi standard. TestCam holds an edge on storage capacity.\n\n"
        "## Recommendations\n"
        "- Upgrade WiFi module to Wi-Fi 6 to close competitive gap.\n"
        "- Add GPS support in next hardware revision.\n"
    ),
    "report_json": {
        "product_name": "TestCam",
        "executive_summary": "A solid product.",
        "specifications": {"sensor": "1/2.7\" CMOS"},
        "sentiment": {
            "score": 0.75,
            "positive_themes": ["Good image quality"],
            "negative_themes": ["Average WiFi"],
            "top_complaints": ["WiFi drops"],
        },
        "competitive_position": {"gap_analysis": ["Competitor leads on WiFi"]},
        "recommendations": ["Upgrade WiFi module"],
    },
}


# ── shared state ──────────────────────────────────────────────────────────────

@pytest.fixture
def ctx():
    return {}


# ── Given ─────────────────────────────────────────────────────────────────────

@given("the report completeness checker is available")
def checker_available():
    from evaluation import report_checker  # noqa


@given("a report with all required JSON keys present", target_fixture="ctx")
def full_report():
    return {"report": copy.deepcopy(_BASE_REPORT)}


@given("the Markdown contains all required section headings", target_fixture="ctx")
def markdown_has_headings(ctx):
    # _BASE_REPORT already contains all required headings — nothing to change
    return ctx


@given("a report with executive_summary missing from JSON", target_fixture="ctx")
def missing_exec_summary():
    r = copy.deepcopy(_BASE_REPORT)
    del r["report_json"]["executive_summary"]
    return {"report": r}


@given("a valid JSON report", target_fixture="ctx")
def valid_json_report():
    return {"report": copy.deepcopy(_BASE_REPORT)}


@given("Markdown that omits the Sentiment section", target_fixture="ctx")
def no_sentiment_heading(ctx):
    import re
    ctx["report"]["markdown"] = re.sub(
        r"## Sentiment\n.*?\n\n", "", ctx["report"]["markdown"], flags=re.DOTALL
    )
    return ctx


@given("a report where sentiment score is 1.5", target_fixture="ctx")
def bad_sentiment_score():
    r = copy.deepcopy(_BASE_REPORT)
    r["report_json"]["sentiment"]["score"] = 1.5
    return {"report": r}


@given("a report with an empty recommendations list", target_fixture="ctx")
def empty_recs():
    r = copy.deepcopy(_BASE_REPORT)
    r["report_json"]["recommendations"] = []
    return {"report": r}


@given("a complete report where competitive_position is null", target_fixture="ctx")
def null_comp_position():
    r = copy.deepcopy(_BASE_REPORT)
    r["report_json"]["competitive_position"] = None
    # Remove the Competitive Position section from Markdown too — allowed when no comparison ran
    r["markdown"] = r["markdown"].replace(
        "## Competitive Position\n"
        "Competitor leads on WiFi standard. TestCam holds an edge on storage capacity.\n\n",
        "",
    )
    return {"report": r}


@given("the standard sample report", target_fixture="ctx")
def std_sample(sample_report):
    return {"report": sample_report}


# ── When ──────────────────────────────────────────────────────────────────────

@when("report completeness is checked", target_fixture="ctx")
def check_report(ctx):
    from evaluation.report_checker import evaluate_report
    ctx["result"] = evaluate_report(ctx["report"])
    return ctx


@when("the report checker runs", target_fixture="ctx")
def run_checker(ctx):
    from evaluation.report_checker import run
    metric = run([ctx["report"]])
    ctx["completeness"] = metric.value
    return ctx


# ── Then ──────────────────────────────────────────────────────────────────────

@then("the report passes")
def report_passes(ctx):
    assert ctx["result"]["passed"], f"Report failed: {ctx['result']}"


@then("the JSON check fails")
def json_check_fails(ctx):
    assert not ctx["result"]["json_check"]["passed"], "Expected JSON check to fail"


@then("the Markdown check fails")
def md_check_fails(ctx):
    assert not ctx["result"]["markdown_check"]["passed"], "Expected Markdown check to fail"


@then(parsers.parse('the issue mentions "{keyword}"'))
def issue_mentions(ctx, keyword):
    issues = (
        ctx["result"].get("json_check", {}).get("issues", [])
        + ctx["result"].get("markdown_check", {}).get("issues", [])
    )
    combined = " ".join(issues).lower()
    assert keyword.lower() in combined, (
        f"Expected '{keyword}' in issues: {issues}"
    )


@then(parsers.parse("report completeness is {value:d} percent"))
def completeness_value(ctx, value):
    assert ctx["completeness"] >= value / 100, (
        f"Report completeness {ctx['completeness']:.0%} < {value}%"
    )
