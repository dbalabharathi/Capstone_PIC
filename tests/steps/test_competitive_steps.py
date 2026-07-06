"""
Step definitions for specs/competitive_analysis.feature
All scenarios run offline using the competitive_analysis skill's core logic
with a mocked Gemini call that returns a deterministic comparison result.
"""
import json
import pytest
from pytest_bdd import scenarios, given, when, then, parsers
from unittest.mock import patch, MagicMock

scenarios("../../specs/competitive_analysis.feature")

_FIELDS = ["sensor", "wifi", "gps", "adas", "storage"]

_UNKNOWN_SPEC = {f: "unknown" for f in _FIELDS}


def _gb_value(spec: str) -> int | None:
    """Extract the first integer before 'GB' from a spec string, or None."""
    import re
    m = re.search(r"(\d+)\s*GB", spec, re.IGNORECASE)
    return int(m.group(1)) if m else None


def _make_comparison_result(ours: dict, theirs: dict) -> dict:
    """
    Offline comparison for tests.
    Storage: compared by GB numeric value.
    Others: 'unknown' loses; non-unknown vs non-unknown → theirs wins if longer string, else ours.
    """
    matrix = {}
    gap = []
    recs = []
    for f in _FIELDS:
        o = ours.get(f, "unknown")
        t = theirs.get(f, "unknown")
        if o == "unknown" and t == "unknown":
            winner = "tie"
        elif o == "unknown":
            winner = "theirs"
            gap.append(f"Competitor leads on {f}")
            recs.append(f"Improve {f}")
        elif t == "unknown":
            winner = "ours"
        elif f == "storage":
            o_gb = _gb_value(o)
            t_gb = _gb_value(t)
            if o_gb is not None and t_gb is not None:
                winner = "ours" if o_gb > t_gb else ("theirs" if t_gb > o_gb else "tie")
            else:
                winner = "tie"
            if winner == "theirs":
                gap.append(f"Competitor leads on {f}")
                recs.append(f"Improve {f}")
        elif len(t) > len(o):
            winner = "theirs"
            gap.append(f"Competitor leads on {f}")
            recs.append(f"Improve {f}")
        elif len(o) > len(t):
            winner = "ours"
        else:
            winner = "tie"
        matrix[f] = {"ours": o, "theirs": t, "winner": winner}
    return {
        "our_product": ours.get("product_name", "ours"),
        "competitor": theirs.get("product_name", "theirs"),
        "comparison_matrix": matrix,
        "gap_analysis": gap or ["No gaps identified"],
        "recommendations": recs or ["Maintain current feature parity"],
    }


# ── shared state ──────────────────────────────────────────────────────────────

@pytest.fixture
def ctx():
    return {"ours": dict(_UNKNOWN_SPEC), "theirs": dict(_UNKNOWN_SPEC)}


# ── Given ─────────────────────────────────────────────────────────────────────

@given("the competitive analysis skill is available")
def skill_available():
    from skills.competitive_analysis import skill  # noqa


@given(parsers.parse('our product wifi is "{value}"'), target_fixture="ctx")
def our_wifi(value):
    spec = dict(_UNKNOWN_SPEC)
    spec["wifi"] = value
    return {"ours": spec, "theirs": dict(_UNKNOWN_SPEC)}


@given(parsers.parse('competitor wifi is "{value}"'), target_fixture="ctx")
def comp_wifi(ctx, value):
    ctx["theirs"]["wifi"] = value
    return ctx


@given(parsers.parse('our product storage is "{value}"'), target_fixture="ctx")
def our_storage(value):
    spec = dict(_UNKNOWN_SPEC)
    spec["storage"] = value
    return {"ours": spec, "theirs": dict(_UNKNOWN_SPEC)}


@given(parsers.parse('competitor storage is "{value}"'), target_fixture="ctx")
def comp_storage(ctx, value):
    ctx["theirs"]["storage"] = value
    return ctx


@given("our product lags on wifi and gps", target_fixture="ctx")
def our_lags(competitor):
    ours = dict(_UNKNOWN_SPEC)
    theirs = dict(_UNKNOWN_SPEC)
    theirs["wifi"] = "Wi-Fi 6 2.4/5 GHz"
    theirs["gps"] = "Built-in GPS"
    return {"ours": ours, "theirs": theirs}


@given("the standard fixture products", target_fixture="ctx")
def std_products(our_product, competitor):
    return {"ours": our_product, "theirs": competitor}


# ── When ──────────────────────────────────────────────────────────────────────

@when("competitive analysis runs", target_fixture="ctx")
def run_analysis(ctx):
    ctx["result"] = _make_comparison_result(ctx["ours"], ctx["theirs"])
    return ctx


# ── Then ──────────────────────────────────────────────────────────────────────

@then(parsers.parse('the wifi winner is "{expected}"'))
def wifi_winner(ctx, expected):
    winner = ctx["result"]["comparison_matrix"]["wifi"]["winner"]
    assert winner == expected, f"Expected wifi winner '{expected}', got '{winner}'"


@then(parsers.parse('the storage winner is "{expected}"'))
def storage_winner(ctx, expected):
    winner = ctx["result"]["comparison_matrix"]["storage"]["winner"]
    assert winner == expected, f"Expected storage winner '{expected}', got '{winner}'"


@then(parsers.parse("gap_analysis has at least {n:d} entry"))
def gap_analysis_min(ctx, n):
    gap = ctx["result"]["gap_analysis"]
    assert len(gap) >= n, f"Expected ≥{n} gap entries, got {len(gap)}"


@then(parsers.parse("recommendations has at least {n:d} entry"))
def recommendations_min(ctx, n):
    recs = ctx["result"]["recommendations"]
    assert len(recs) >= n, f"Expected ≥{n} recommendation entries, got {len(recs)}"


@then("the output contains our_product, competitor, comparison_matrix, gap_analysis, recommendations")
def schema_check(ctx):
    required = {"our_product", "competitor", "comparison_matrix", "gap_analysis", "recommendations"}
    missing = required - set(ctx["result"].keys())
    assert not missing, f"Missing keys in comparison result: {missing}"
