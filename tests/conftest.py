"""
Pytest fixtures shared across all tests.
All fixtures are offline — no GCP calls, no LLM calls.
"""
import json
from pathlib import Path

import pytest

FIXTURE_DIR = Path(__file__).parent.parent / "evaluation" / "fixtures"

OUR_PRODUCT = {
    "product_name": "Hikvision X1",
    "sensor":  "1/1.8\" Progressive CMOS",
    "wifi":    "unknown",
    "gps":     "unknown",
    "adas":    "unknown",
    "storage": "MicroSD up to 256 GB",
}

COMPETITOR = {
    "product_name": "70mai A810",
    "sensor":  "1/1.8\" Sony STARVIS 2 IMX678",
    "wifi":    "Wi-Fi 5 2.4/5 GHz",
    "gps":     "Built-in GPS",
    "adas":    "ADAS+ (FCWS, LDWS, FCMR)",
    "storage": "MicroSD up to 512 GB",
}

SAMPLE_REPORT = {
    "markdown": (
        "# Executive Report — Hikvision X1\n\n"
        "## Executive Summary\nSolid camera with storage advantage.\n\n"
        "## Specifications\nSensor: 1/1.8\" Progressive CMOS\n\n"
        "## Sentiment\nScore: 0.74\n\n"
        "## Competitive Position\nCompetitor leads on WiFi.\n\n"
        "## Recommendations\n- Add WiFi 5 support.\n"
    ),
    "report_json": {
        "product_name": "Hikvision X1",
        "executive_summary": "A solid IP camera with strong storage.",
        "specifications": {"sensor": "1/1.8\" Progressive CMOS", "storage": "256 GB"},
        "sentiment": {
            "score": 0.74,
            "positive_themes": ["Image quality"],
            "negative_themes": ["No WiFi"],
            "top_complaints": ["No WiFi"],
        },
        "competitive_position": {"gap_analysis": ["Competitor leads on WiFi"]},
        "recommendations": ["Upgrade WiFi"],
    },
}

SAMPLE_REVIEWS = [
    "Great image quality even at night.",
    "Easy to install and configure.",
    "No WiFi is a downside.",
    "Excellent IR range.",
    "App is a bit slow.",
]


@pytest.fixture
def our_product():
    return OUR_PRODUCT.copy()


@pytest.fixture
def competitor():
    return COMPETITOR.copy()


@pytest.fixture
def sample_report():
    return SAMPLE_REPORT


@pytest.fixture
def sample_reviews():
    return SAMPLE_REVIEWS


@pytest.fixture
def spec_fixtures():
    return json.loads((FIXTURE_DIR / "spec_ground_truth.json").read_text())


@pytest.fixture
def sentiment_fixtures():
    return json.loads((FIXTURE_DIR / "sentiment_ground_truth.json").read_text())


@pytest.fixture
def hallucination_fixtures():
    return json.loads((FIXTURE_DIR / "hallucination_cases.json").read_text())
