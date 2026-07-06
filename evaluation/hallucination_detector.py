"""
Hallucination detector — SRS §12: rate <2%.

Strategy: LLM-as-judge (Gemini) checks each spec field against its source text.
A field is HALLUCINATED if the model asserted a non-unknown value that is NOT
supported by the source text.

Hallucination rate = hallucinated_fields / total_non_unknown_fields
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import vertexai
from vertexai.generative_models import GenerativeModel

from evaluation.metrics import MetricName, MetricResult, make_result
from infra.spec_schema import spec_fields_for

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "hallucination_cases.json"
MODEL = "gemini-2.0-flash-001"

JUDGE_SYSTEM = """You are a hallucination detection judge for a product specification extraction system.

Given:
  SOURCE TEXT — the raw product page text the model had access to
  FIELD       — the specification field being checked
  VALUE       — what the model output for that field

Determine whether the VALUE is GROUNDED in the SOURCE TEXT.

Rules:
- "unknown" is always GROUNDED (the model correctly abstained).
- A non-unknown value is GROUNDED if it can be directly inferred or quoted from the source text.
- A non-unknown value is HALLUCINATED if it is not mentioned or clearly implied in the source text.

Respond with exactly one word: GROUNDED or HALLUCINATED"""


def _is_grounded(source_text: str, field: str, value: str) -> bool:
    if value.strip().lower() == "unknown":
        return True

    vertexai.init(
        project=os.environ.get("GCP_PROJECT_ID"),
        location=os.environ.get("GCP_REGION", "us-central1"),
    )
    model = GenerativeModel(MODEL, system_instruction=JUDGE_SYSTEM)
    prompt = (
        f"SOURCE TEXT:\n{source_text}\n\n"
        f"FIELD: {field}\n"
        f"VALUE: {value}"
    )
    response = model.generate_content(prompt)
    return response.text.strip().upper() == "GROUNDED"


def evaluate_case(
    source_text: str,
    model_output: dict[str, str],
    category: str = "",
    expected_hallucinated: list[str] | None = None,
) -> dict[str, Any]:
    """
    Detect hallucinations in a single spec extraction result.

    Args:
        category: Product category — determines which spec fields apply
                  (see infra/spec_schema.py). Falls back to the default
                  IP-Camera/Dashcam field set when not provided.

    Returns:
        { field_verdicts, hallucinated_fields, total_asserted,
          hallucination_count, case_rate, matches_expected }
    """
    field_verdicts: dict[str, str] = {}
    hallucinated: list[str] = []
    total_asserted = 0

    for field in spec_fields_for(category):
        value = str(model_output.get(field, "unknown")).strip()
        if value.lower() != "unknown":
            total_asserted += 1
            grounded = _is_grounded(source_text, field, value)
            verdict = "GROUNDED" if grounded else "HALLUCINATED"
            field_verdicts[field] = verdict
            if not grounded:
                hallucinated.append(field)
        else:
            field_verdicts[field] = "UNKNOWN_SKIPPED"

    case_rate = len(hallucinated) / total_asserted if total_asserted else 0.0

    matches_expected = None
    if expected_hallucinated is not None:
        matches_expected = set(hallucinated) == set(expected_hallucinated)

    return {
        "field_verdicts": field_verdicts,
        "hallucinated_fields": hallucinated,
        "total_asserted": total_asserted,
        "hallucination_count": len(hallucinated),
        "case_rate": case_rate,
        "matches_expected": matches_expected,
    }


def run(
    cases: list[dict] | None = None,
) -> MetricResult:
    """
    Run hallucination detection across all test cases.

    Args:
        cases: List of dicts with keys: source_text, model_output, expected_hallucinated.
               If None, loads from fixtures/hallucination_cases.json.

    Returns:
        MetricResult for HALLUCINATION_RATE.
    """
    if cases is None:
        cases = json.loads(FIXTURE_PATH.read_text())
        cases = [
            {
                "source_text": c["source_text"],
                "model_output": c["model_output"],
                "category": c.get("category", ""),
                "expected_hallucinated": c.get("expected_hallucinated_fields"),
            }
            for c in cases
        ]

    total_asserted = 0
    total_hallucinated = 0
    case_details: list[dict] = []

    for i, case in enumerate(cases):
        result = evaluate_case(
            source_text=case["source_text"],
            model_output=case["model_output"],
            category=case.get("category", ""),
            expected_hallucinated=case.get("expected_hallucinated"),
        )
        result["case_id"] = i
        case_details.append(result)
        total_asserted += result["total_asserted"]
        total_hallucinated += result["hallucination_count"]

    overall_rate = total_hallucinated / total_asserted if total_asserted else 0.0

    return make_result(
        MetricName.HALLUCINATION_RATE,
        overall_rate,
        details={
            "total_asserted_fields": total_asserted,
            "total_hallucinated": total_hallucinated,
            "cases": case_details,
        },
    )
