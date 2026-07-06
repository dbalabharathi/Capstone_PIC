import os
"""
review_analysis skill — FR-003
Extracts sentiment, themes, and complaints from customer reviews.
Uses Gemini 2.0 Flash. Accuracy target: ≥90%.
"""
import json
import re
from typing import Any

import vertexai
from vertexai.generative_models import GenerativeModel

from infra import gcs, firestore as fs

MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")

SYSTEM_PROMPT = """You are a review intelligence agent.

Analyze the customer reviews and return structured sentiment data.

Rules:
1. Base findings strictly on the provided review text only.
2. sentiment_score: float 0.0 (very negative) to 1.0 (very positive).
3. positive_themes: 3–7 recurring positive aspects.
4. negative_themes: 3–7 recurring negative aspects.
5. top_complaints: 3–5 most frequently mentioned specific complaints.
6. Return ONLY valid JSON — no markdown fences, no prose.

Output schema:
{
  "product_name": "<string>",
  "sentiment_score": <float 0.0–1.0>,
  "positive_themes": ["<string>", ...],
  "negative_themes": ["<string>", ...],
  "top_complaints": ["<string>", ...],
  "review_count": <int>
}"""


def _parse_result(raw: str) -> dict:
    cleaned = re.sub(r"```(?:json)?|```", "", raw).strip()
    return json.loads(cleaned)


def _build_combined(reviews: list[str], max_chars: int = 12000) -> tuple[str, int]:
    """
    Join reviews up to max_chars, returning (combined_text, actual_count).
    Counts only the reviews that fit so review_count reflects what the model saw.
    """
    sep = "\n---\n"
    combined = ""
    count = 0
    for review in reviews:
        piece = (sep if combined else "") + review
        if len(combined) + len(piece) > max_chars:
            break
        combined += piece
        count += 1
    return combined, count


def run(
    product_name: str,
    reviews: list[str],
    product_id: str | None = None,
) -> dict[str, Any]:
    """
    Analyse customer reviews for a product.

    Args:
        product_name: Human-readable product name.
        reviews:      List of raw review strings.
        product_id:   Optional Firestore product document id.

    Returns:
        Dict with keys: product_name, sentiment_score, positive_themes,
                        negative_themes, top_complaints, review_count
    """
    vertexai.init()
    model = GenerativeModel(MODEL, system_instruction=SYSTEM_PROMPT)

    combined, actual_count = _build_combined(reviews)
    prompt = (
        f"Product: {product_name}\nNumber of reviews: {actual_count}\n\nReviews:\n{combined}"
    )

    response = model.generate_content(prompt)
    result = _parse_result(response.text)
    result["product_name"] = product_name
    # Override any LLM-produced count with the actual count of reviews analyzed.
    result["review_count"] = actual_count

    if product_id:
        fs.save_report(product_id, "sentiment", "json", json.dumps(result))

    cache_key = product_name.lower().replace(" ", "_")
    gcs.write(f"reviews/{cache_key}_analysis.json", json.dumps(result, indent=2))

    return result
