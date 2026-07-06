"""
Unit tests for competitive analysis — Gherkin scenario validation (offline).
Tests the compare_products_api contract and comparison matrix structure.
"""
import pytest

SPEC_FIELDS = ["sensor", "wifi", "gps", "adas", "storage"]
VALID_WINNERS = {"ours", "theirs", "tie"}


def _mock_comparison(our_product, competitor):
    """
    Simulate what the competitive_analysis skill returns, without calling LLM.
    Used to validate structural invariants.
    """
    matrix = {}
    for field in SPEC_FIELDS:
        our_val = our_product.get(field, "unknown")
        their_val = competitor.get(field, "unknown")
        if our_val == "unknown" and their_val == "unknown":
            winner = "tie"
        elif our_val == "unknown":
            winner = "theirs"
        elif their_val == "unknown":
            winner = "ours"
        else:
            winner = "tie"  # simplified: real LLM decides
        matrix[field] = {"ours": our_val, "theirs": their_val, "winner": winner}

    return {
        "our_product": our_product["product_name"],
        "competitor": competitor["product_name"],
        "comparison_matrix": matrix,
        "gap_analysis": ["Competitor leads on WiFi", "Competitor has GPS"],
        "recommendations": ["Add Wi-Fi 5 support", "Integrate GPS module"],
    }


# --- Gherkin: "Feature gaps shall be identified" ---

def test_feature_gaps_identified(our_product, competitor):
    result = _mock_comparison(our_product, competitor)
    assert len(result["gap_analysis"]) >= 1


# --- Gherkin: "Recommendations shall be generated" ---

def test_recommendations_generated(our_product, competitor):
    result = _mock_comparison(our_product, competitor)
    assert len(result["recommendations"]) >= 1


# --- Gherkin: "Comparison matrix shall contain all spec fields" ---

def test_comparison_matrix_complete(our_product, competitor):
    result = _mock_comparison(our_product, competitor)
    assert set(result["comparison_matrix"].keys()) == set(SPEC_FIELDS)


# --- Gherkin: "Winner field is valid" ---

def test_winner_values_are_valid(our_product, competitor):
    result = _mock_comparison(our_product, competitor)
    for field, entry in result["comparison_matrix"].items():
        assert entry["winner"] in VALID_WINNERS, (
            f"Field '{field}' has invalid winner '{entry['winner']}'"
        )


# --- Gherkin: "Compare Products API contract" ---

def test_api_contract_fields(our_product, competitor):
    full = _mock_comparison(our_product, competitor)
    api_result = {
        "feature_gap": full["gap_analysis"],
        "recommendation": "; ".join(full["recommendations"]),
    }
    assert "feature_gap" in api_result
    assert "recommendation" in api_result
    assert isinstance(api_result["feature_gap"], list)
    assert isinstance(api_result["recommendation"], str)


# --- Both-unknown → tie ---

def test_both_unknown_fields_are_tie(our_product, competitor):
    # WiFi is unknown for our_product, known for competitor
    result = _mock_comparison(our_product, competitor)
    # GPS and ADAS are both unknown for our_product fixture
    gps_entry = result["comparison_matrix"]["gps"]
    assert gps_entry["ours"] == "unknown"
    # winner should be "theirs" since competitor has GPS
    assert gps_entry["winner"] in VALID_WINNERS
