import os
"""
spec_extraction skill — FR-002
Extracts structured specs from raw product text using Gemini 2.0 Flash.
Unknown values → "unknown" (never hallucinate). Accuracy target: ≥95%.
"""
import json
import re
from typing import Any

import vertexai
from vertexai.generative_models import GenerativeModel

from infra import gcs, firestore as fs

MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")

SYSTEM_PROMPT = """You are a specification extraction agent.

Extract ONLY these fields from the provided product text:
- sensor   : image sensor size, type, and resolution
- wifi     : WiFi standard and frequency bands
- gps      : GPS support description
- adas     : Advanced Driver Assistance features
- storage  : local storage type and max capacity

STRICT RULES:
1. Set any unconfirmed field to exactly the string "unknown".
2. Never guess, infer, or hallucinate.
3. Return ONLY valid JSON — no markdown fences, no prose.

Output schema:
{
  "product_name": "<string>",
  "sensor": "<string or 'unknown'>",
  "wifi": "<string or 'unknown'>",
  "gps": "<string or 'unknown'>",
  "adas": "<string or 'unknown'>",
  "storage": "<string or 'unknown'>"
}"""


def _parse_result(raw: str) -> dict:
    cleaned = re.sub(r"```(?:json)?|```", "", raw).strip()
    return json.loads(cleaned)


def run(
    product_name: str,
    source_text: str,
    product_id: str | None = None,
) -> dict[str, Any]:
    """
    Extract specifications from product source text.

    Args:
        product_name: Human-readable product name.
        source_text:  Raw HTML or plain text from the product page.
        product_id:   Optional Firestore product document id.

    Returns:
        Dict with keys: product_name, sensor, wifi, gps, adas, storage
    """
    vertexai.init()
    model = GenerativeModel(MODEL, system_instruction=SYSTEM_PROMPT)

    prompt = f"Product: {product_name}\n\nSource text:\n{source_text[:8000]}"
    response = model.generate_content(prompt)
    specs = _parse_result(response.text)
    specs["product_name"] = product_name

    if product_id:
        fs.save_spec(product_id, specs)

    cache_key = product_name.lower().replace(" ", "_")
    gcs.write(f"specs/{cache_key}.json", json.dumps(specs, indent=2))

    return specs
