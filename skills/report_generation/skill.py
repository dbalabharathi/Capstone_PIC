import os
"""
report_generation skill — FR-005
Generates executive reports in Markdown + JSON using Gemini 2.0 Flash.
Completeness target: 100%.
"""
import json
import re
from typing import Any

import vertexai
from vertexai.generative_models import GenerativeModel

from infra import gcs, firestore as fs

MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")

DELIMITER = "<<<JSON>>>"

REQUIRED_JSON_KEYS = {
    "product_name", "executive_summary", "specifications",
    "sentiment", "competitive_position", "recommendations",
}

SYSTEM_PROMPT = f"""You are an executive report generation agent.

Synthesize product data into a concise, executive-ready report.

Required sections:
1. Executive Summary (2–3 sentences)
2. Specifications Overview
3. Customer Sentiment (include numeric score)
4. Competitive Position (omit only if no comparison data provided)
5. Top Recommendations (3–5 bullet points)

Produce BOTH formats — Markdown first, then JSON — separated by exactly:
{DELIMITER}

JSON schema:
{{
  "product_name": "<string>",
  "executive_summary": "<string>",
  "specifications": {{ ... }},
  "sentiment": {{ "score": <float>, "positive_themes": [...], "negative_themes": [...], "top_complaints": [...] }},
  "competitive_position": {{ ... }} or null,
  "recommendations": ["<string>", ...]
}}

Return nothing else."""


def _split_output(raw: str) -> tuple[str, str]:
    if DELIMITER not in raw:
        raise ValueError(f"Model output missing '{DELIMITER}' delimiter.")
    md_part, json_part = raw.split(DELIMITER, 1)
    return md_part.strip(), json_part.strip()


def _parse_json(raw_json: str) -> dict:
    cleaned = re.sub(r"```(?:json)?|```", "", raw_json).strip()
    data = json.loads(cleaned)
    missing = REQUIRED_JSON_KEYS - set(data.keys())
    if missing:
        raise ValueError(f"Report JSON missing required keys: {missing}")
    return data


def _normalize_sentiment(sentiment: dict) -> dict:
    """
    Normalize the sentiment dict so the LLM always sees the key 'score'.
    review_analysis returns 'sentiment_score'; the report schema requires 'score'.
    """
    if "sentiment_score" in sentiment and "score" not in sentiment:
        sentiment = {**sentiment, "score": sentiment["sentiment_score"]}
    return sentiment


def run(
    product_name: str,
    specs: dict,
    sentiment: dict,
    comparison: dict | None = None,
    product_id: str | None = None,
) -> dict[str, Any]:
    """
    Generate an executive report.

    Args:
        product_name: Human-readable product name.
        specs:        Output of spec_extraction skill.
        sentiment:    Output of review_analysis skill.
        comparison:   Output of competitive_analysis skill (optional).
        product_id:   Optional Firestore id to persist results.

    Returns:
        Dict with keys: markdown, report_json
    """
    vertexai.init()
    model = GenerativeModel(MODEL, system_instruction=SYSTEM_PROMPT)

    payload: dict = {
        "product_name": product_name,
        "specifications": specs,
        "sentiment": _normalize_sentiment(sentiment),
    }
    if comparison:
        payload["competitive_position"] = comparison

    prompt = f"Generate the executive report for:\n\n{json.dumps(payload, indent=2)}"
    response = model.generate_content(prompt)

    markdown, raw_json = _split_output(response.text)
    report_json = _parse_json(raw_json)

    if product_id:
        fs.save_report(product_id, "executive", "markdown", markdown)
        fs.save_report(product_id, "executive", "json", json.dumps(report_json))

    cache_key = product_name.lower().replace(" ", "_")
    gcs.write(f"reports/{cache_key}_executive.md", markdown, content_type="text/markdown")
    gcs.write(f"reports/{cache_key}_executive.json", json.dumps(report_json, indent=2))

    return {"markdown": markdown, "report_json": report_json}
