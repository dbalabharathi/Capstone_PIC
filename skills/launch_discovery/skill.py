import os
"""
launch_discovery skill — FR-001
Discovers newly launched products for a given category, brand, and timeline.
Uses Gemini 2.0 Flash via Vertex AI.
"""
import json
import re
from datetime import datetime, timedelta
from typing import Any

import vertexai
from vertexai.generative_models import GenerativeModel

from infra import gcs, firestore as fs

MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")

SYSTEM_PROMPT = """You are a product discovery agent. Your job is to find newly launched products
matching the given category and brand within a specified timeline.

Rules:
- Only return products genuinely launched within the timeline window.
- Never fabricate product names or specifications.
- If a launch date cannot be confirmed, set launch_date to null.
- Return ONLY valid JSON — no markdown fences, no prose.

Output schema:
{
  "products": [
    {
      "name": "<string>",
      "brand": "<string>",
      "category": "<string>",
      "launch_date": "<YYYY-MM-DD or null>",
      "source_url": "<string or null>"
    }
  ],
  "total_found": <int>,
  "query_meta": { "category": "<string>", "brand": "<string>", "timeline": "<string>" }
}"""

TIMELINE_DAYS = {"30d": 30, "60d": 60, "90d": 90, "180d": 180, "365d": 365}


def _cutoff_date(timeline: str) -> str:
    days = TIMELINE_DAYS.get(timeline, 30)
    return (datetime.utcnow() - timedelta(days=days)).strftime("%Y-%m-%d")


def _parse_result(raw: str) -> dict:
    cleaned = re.sub(r"```(?:json)?|```", "", raw).strip()
    return json.loads(cleaned)


def _save_products(products: list[dict]) -> list[str]:
    ids = []
    for p in products:
        doc_id = fs.save_product(p)
        ids.append(doc_id)
    return ids


def run(category: str, brand: str, timeline: str = "30d") -> dict[str, Any]:
    """
    Discover newly launched products.

    Args:
        category: Product category (e.g. "IP Camera")
        brand:    Brand name (e.g. "Hikvision")
        timeline: Lookback window — "30d", "90d", "180d", etc.

    Returns:
        Dict with keys: products, total_found, query_meta
    """
    vertexai.init()
    model = GenerativeModel(MODEL, system_instruction=SYSTEM_PROMPT)

    cutoff = _cutoff_date(timeline)
    prompt = (
        f"Find all {category} products launched by {brand} since {cutoff} ({timeline} window).\n"
        f"Category: {category}\nBrand: {brand}\nTimeline: {timeline}\n"
        "Return results as JSON matching the output schema."
    )

    response = model.generate_content(prompt)
    result = _parse_result(response.text)

    _save_products(result.get("products", []))

    cache_path = f"specs/{brand.lower().replace(' ', '_')}_{category.lower().replace(' ', '_')}_discovery.json"
    gcs.write(cache_path, json.dumps(result, indent=2))

    return result
