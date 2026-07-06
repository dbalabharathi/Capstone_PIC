import os
"""
competitive_analysis skill — FR-004
Feature comparison matrix, gap analysis, recommendations.
Uses Gemini 2.0 Flash.
"""
import json
import re
from typing import Any

import vertexai
from vertexai.generative_models import GenerativeModel

from infra import gcs, firestore as fs

MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")

SYSTEM_PROMPT = """You are a competitive intelligence agent.

Compare two products ("ours" vs "competitor") and produce:
1. A feature comparison matrix for: sensor, wifi, gps, adas, storage.
2. gap_analysis: list of areas where the competitor leads.
3. recommendations: concrete actions to close the identified gaps.

Rules:
- Use only the provided data — no external knowledge.
- "winner": "ours" | "theirs" | "tie". Both unknown → "tie".
- At least 1 entry each in gap_analysis and recommendations.
- Return ONLY valid JSON — no markdown fences, no prose.

Output schema:
{
  "our_product": "<string>",
  "competitor": "<string>",
  "comparison_matrix": {
    "<feature>": { "ours": "<string>", "theirs": "<string>", "winner": "ours|theirs|tie" }
  },
  "gap_analysis": ["<string>", ...],
  "recommendations": ["<string>", ...]
}"""


def _parse_result(raw: str) -> dict:
    cleaned = re.sub(r"```(?:json)?|```", "", raw).strip()
    return json.loads(cleaned)


def run(
    our_product: dict,
    competitor: dict,
    our_product_id: str | None = None,
) -> dict[str, Any]:
    """
    Compare two products and return gap analysis with recommendations.

    Args:
        our_product:     Specs dict for our product.
        competitor:      Specs dict for the competitor.
        our_product_id:  Optional Firestore id to persist the report.

    Returns:
        Dict with: our_product, competitor, comparison_matrix, gap_analysis, recommendations
    """
    vertexai.init()
    model = GenerativeModel(MODEL, system_instruction=SYSTEM_PROMPT)

    prompt = (
        f"Our product specs:\n{json.dumps(our_product, indent=2)}\n\n"
        f"Competitor specs:\n{json.dumps(competitor, indent=2)}"
    )

    response = model.generate_content(prompt)
    result = _parse_result(response.text)

    if our_product_id:
        fs.save_report(our_product_id, "competitor_comparison", "json", json.dumps(result))

    our_name = our_product.get("product_name", "ours")
    comp_name = competitor.get("product_name", "comp")
    key = f"{our_name}_vs_{comp_name}".lower().replace(" ", "_")
    gcs.write(f"reports/{key}_comparison.json", json.dumps(result, indent=2))

    return result


def compare_products_api(our_product: dict, competitor: dict) -> dict[str, Any]:
    """SRS §10 Compare Products API — slim contract."""
    full = run(our_product, competitor)
    return {
        "feature_gap": full.get("gap_analysis", []),
        "recommendation": "; ".join(full.get("recommendations", [])),
    }
