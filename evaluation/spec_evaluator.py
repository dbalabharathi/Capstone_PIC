"""
Spec extraction evaluator — SRS §12: accuracy ≥95%.

Scoring logic:
  - Each spec field (sensor, wifi, gps, adas, storage) is scored independently.
  - A field is CORRECT if the model output semantically matches the ground truth,
    or both are "unknown".
  - A field is WRONG if the model produced a value when ground truth is "unknown"
    (hallucination) or produced the wrong value.
  - Accuracy = correct_fields / total_fields across all test cases.

Matching uses an LLM judge for semantic equivalence (e.g. "Wi-Fi 5" == "IEEE 802.11ac").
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

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "spec_ground_truth.json"
MODEL = "gemini-2.0-flash-001"

JUDGE_PROMPT = """You are a specification accuracy judge.

Determine if the MODEL OUTPUT value is semantically equivalent to the GROUND TRUTH value
for a product specification field.

Rules:
- "unknown" == "unknown" → MATCH
- Any non-unknown value vs "unknown" → NO MATCH (hallucination or miss)
- "unknown" vs any non-unknown → NO MATCH (model missed it)
- Abbreviations and equivalent terms count as a MATCH (e.g. "Wi-Fi 5" == "802.11ac").
- Minor wording differences don't matter if the technical meaning is the same.

Respond with exactly one word: MATCH or NO_MATCH"""


def _judge_field(field: str, model_val: str, truth_val: str) -> bool:
    """Use Gemini as a semantic judge for one field comparison."""
    if model_val.strip().lower() == truth_val.strip().lower():
        return True

    model = GenerativeModel(MODEL, system_instruction=JUDGE_PROMPT)
    prompt = (
        f"Field: {field}\n"
        f"GROUND TRUTH: {truth_val}\n"
        f"MODEL OUTPUT: {model_val}"
    )
    response = model.generate_content(prompt)
    return response.text.strip().upper() == "MATCH"


def evaluate_case(
    model_output: dict[str, str],
    ground_truth: dict[str, str],
    category: str = "",
    use_llm_judge: bool = True,
) -> dict[str, Any]:
    """
    Score one spec extraction result against ground truth.

    Args:
        category: Product category — determines which spec fields apply
                  (see infra/spec_schema.py). Falls back to the default
                  IP-Camera/Dashcam field set when not provided.

    Returns:
        { field_results: {field: bool}, correct: int, total: int, accuracy: float }
    """
    fields = spec_fields_for(category)
    field_results: dict[str, bool] = {}
    for field in fields:
        model_val = str(model_output.get(field, "unknown")).strip()
        truth_val = str(ground_truth.get(field, "unknown")).strip()

        if use_llm_judge:
            correct = _judge_field(field, model_val, truth_val)
        else:
            correct = model_val.lower() == truth_val.lower()

        field_results[field] = correct

    correct = sum(field_results.values())
    total = len(fields)
    return {
        "field_results": field_results,
        "correct": correct,
        "total": total,
        "accuracy": correct / total,
    }


def run(
    predictions: list[dict] | None = None,
    use_llm_judge: bool = True,
) -> MetricResult:
    """
    Run spec extraction evaluation.

    Args:
        predictions:   List of model outputs. If None, the skill is called live
                       on fixture source texts.
        use_llm_judge: Use Gemini for semantic field matching (True) or exact
                       string match (False, faster for unit tests).

    Returns:
        MetricResult for SPEC_ACCURACY.
    """
    vertexai.init(
        project=os.environ.get("GCP_PROJECT_ID"),
        location=os.environ.get("GCP_REGION", "us-central1"),
    )

    fixtures = json.loads(FIXTURE_PATH.read_text())

    if predictions is None:
        from skills.spec_extraction.skill import run as extract
        predictions = [
            extract(product_name=f["product_name"], source_text=f["source_text"])
            for f in fixtures
        ]

    if len(predictions) != len(fixtures):
        raise ValueError(
            f"predictions length ({len(predictions)}) does not match "
            f"fixtures length ({len(fixtures)}). Results would be silently truncated."
        )

    all_correct, all_total = 0, 0
    case_details: list[dict] = []

    for fixture, pred in zip(fixtures, predictions):
        result = evaluate_case(
            model_output=pred,
            ground_truth=fixture["ground_truth"],
            category=fixture.get("category", ""),
            use_llm_judge=use_llm_judge,
        )
        result["product_name"] = fixture["product_name"]
        case_details.append(result)
        all_correct += result["correct"]
        all_total += result["total"]

    overall_accuracy = all_correct / all_total if all_total else 0.0

    return make_result(
        MetricName.SPEC_ACCURACY,
        overall_accuracy,
        details={
            "total_fields": all_total,
            "correct_fields": all_correct,
            "cases": case_details,
        },
    )
