"""
Shared pytest-bdd infrastructure for all step definition files.
All fixtures here are offline — no GCP calls, no LLM calls.
"""
import json
from pathlib import Path

import pytest

FIXTURE_DIR = Path(__file__).parent.parent.parent / "evaluation" / "fixtures"
SPEC_FIELDS = ["sensor", "wifi", "gps", "adas", "storage"]


@pytest.fixture
def spec_ground_truth():
    return json.loads((FIXTURE_DIR / "spec_ground_truth.json").read_text())


@pytest.fixture
def sentiment_ground_truth():
    return json.loads((FIXTURE_DIR / "sentiment_ground_truth.json").read_text())


@pytest.fixture
def hallucination_fixtures():
    return json.loads((FIXTURE_DIR / "hallucination_cases.json").read_text())


@pytest.fixture
def sample_report():
    return {
        "markdown": (
            "# Executive Report — Hikvision X1\n\n"
            "## Executive Summary\nSolid camera with strong storage.\n\n"
            "## Specifications\nSensor: 1/1.8\" Progressive CMOS\n\n"
            "## Sentiment\nScore: 0.74\n\n"
            "## Competitive Position\nCompetitor leads on WiFi.\n\n"
            "## Recommendations\n- Add WiFi 5 support.\n"
        ),
        "report_json": {
            "product_name": "Hikvision X1",
            "executive_summary": "A solid IP camera with strong storage.",
            "specifications": {"sensor": "1/1.8\" Progressive CMOS"},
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


@pytest.fixture
def our_product():
    return {
        "product_name": "Hikvision X1",
        "sensor": "1/1.8\" Progressive CMOS",
        "wifi": "unknown",
        "gps": "unknown",
        "adas": "unknown",
        "storage": "MicroSD up to 256 GB",
    }


@pytest.fixture
def competitor():
    return {
        "product_name": "70mai A810",
        "sensor": "1/1.8\" Sony STARVIS 2",
        "wifi": "Wi-Fi 5 2.4/5 GHz",
        "gps": "Built-in GPS",
        "adas": "ADAS+ (FCWS, LDWS)",
        "storage": "MicroSD up to 512 GB",
    }
