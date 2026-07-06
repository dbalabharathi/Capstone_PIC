"""
Step definitions for specs/review_analysis.feature
All scenarios run offline against in-memory prediction dicts.
"""
import pytest
from pytest_bdd import scenarios, given, when, then, parsers

scenarios("../../specs/review_analysis.feature")


# ── shared state ──────────────────────────────────────────────────────────────

@pytest.fixture
def ctx():
    return {}


# ── Given ─────────────────────────────────────────────────────────────────────

@given("the sentiment evaluator is available")
def evaluator_available():
    from evaluation import sentiment_evaluator  # noqa


@given(parsers.parse("a sentiment prediction with score {score:f}"), target_fixture="ctx")
def prediction_score(score):
    return {"prediction": {"sentiment_score": score, "positive_themes": [],
                           "negative_themes": [], "top_complaints": []}}


@given(parsers.parse("a sentiment prediction with positive themes \"{themes}\""), target_fixture="ctx")
def prediction_positive_themes(themes):
    theme_list = [t.strip() for t in themes.split(",")]
    return {"prediction": {"sentiment_score": 0.75, "positive_themes": theme_list,
                           "negative_themes": [], "top_complaints": []}}


@given(parsers.parse("a sentiment prediction with negative themes \"{themes}\""), target_fixture="ctx")
def prediction_negative_themes(themes):
    theme_list = [t.strip() for t in themes.split(",")]
    return {"prediction": {"sentiment_score": 0.75, "positive_themes": [],
                           "negative_themes": theme_list, "top_complaints": []}}


@given(parsers.parse("ground truth sentiment score range is {low:f} to {high:f}"), target_fixture="ctx")
def gt_score_range(ctx, low, high):
    ctx["ground_truth"] = {"sentiment_score_min": low, "sentiment_score_max": high,
                           "must_include_positive": [], "must_include_negative": []}
    return ctx


@given(parsers.parse('ground truth must include positive keywords "{keywords}"'), target_fixture="ctx")
def gt_positive_keywords(ctx, keywords):
    kw_list = [k.strip() for k in keywords.split(",")]
    ctx.setdefault("ground_truth", {})["must_include_positive"] = kw_list
    ctx["ground_truth"].setdefault("sentiment_score_min", 0.0)
    ctx["ground_truth"].setdefault("sentiment_score_max", 1.0)
    ctx["ground_truth"].setdefault("must_include_negative", [])
    return ctx


@given(parsers.parse('ground truth must include negative keywords "{keywords}"'), target_fixture="ctx")
def gt_negative_keywords(ctx, keywords):
    kw_list = [k.strip() for k in keywords.split(",")]
    ctx.setdefault("ground_truth", {})["must_include_negative"] = kw_list
    ctx["ground_truth"].setdefault("sentiment_score_min", 0.0)
    ctx["ground_truth"].setdefault("sentiment_score_max", 1.0)
    ctx["ground_truth"].setdefault("must_include_positive", [])
    return ctx


@given("the standard sentiment fixtures", target_fixture="ctx")
def std_fixtures(sentiment_ground_truth):
    return {"fixtures": sentiment_ground_truth}


# ── When ──────────────────────────────────────────────────────────────────────

@when("sentiment accuracy is evaluated", target_fixture="ctx")
def eval_sentiment(ctx):
    from evaluation.sentiment_evaluator import evaluate_case
    ctx["result"] = evaluate_case(ctx["prediction"], ctx["ground_truth"])
    return ctx


@when("the sentiment evaluator runs against fixtures", target_fixture="ctx")
def eval_fixtures(ctx):
    from evaluation.sentiment_evaluator import evaluate_case
    fixtures = ctx["fixtures"]
    passing = 0
    for f in fixtures:
        gt = f["ground_truth"]
        # Build a synthetic "perfect" prediction that satisfies all ground-truth criteria
        mid_score = (gt["sentiment_score_min"] + gt["sentiment_score_max"]) / 2
        perfect_pred = {
            "sentiment_score": mid_score,
            "positive_themes": gt.get("must_include_positive", []),
            "negative_themes": gt.get("must_include_negative", []),
            "top_complaints": [],
        }
        if evaluate_case(perfect_pred, gt)["passed"]:
            passing += 1
    ctx["accuracy"] = passing / len(fixtures) if fixtures else 0.0
    return ctx


# ── Then ──────────────────────────────────────────────────────────────────────

@then("the score check passes")
def score_passes(ctx):
    assert ctx["result"]["score_ok"], f"Score check failed: {ctx['result']}"


@then("the score check fails")
def score_fails(ctx):
    assert not ctx["result"]["score_ok"], "Expected score check to fail"


@then("the positive theme coverage passes")
def positive_passes(ctx):
    assert ctx["result"]["positive_coverage_ok"], "Positive coverage check failed"


@then("the negative theme coverage passes")
def negative_passes(ctx):
    assert ctx["result"]["negative_coverage_ok"], "Negative coverage check failed"


@then(parsers.parse("sentiment accuracy is at least {threshold:d} percent"))
def sentiment_threshold(ctx, threshold):
    acc = ctx["accuracy"]
    assert acc >= threshold / 100, f"Sentiment accuracy {acc:.1%} < {threshold}%"
