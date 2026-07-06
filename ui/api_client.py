"""
API client — thin wrapper around the ADK FastAPI backend and Firestore.

Read operations go directly to Firestore (fast, no agent overhead).
Write / pipeline operations POST to the ADK backend.
"""
from __future__ import annotations

import json
import os
from typing import Any

import requests

from infra.firestore import get_client as _firestore_client

BACKEND_URL = os.environ.get("PIC_BACKEND_URL", "http://localhost:8000")


# ── Pipeline trigger ───────────────────────────────────────────────────────────

def run_pipeline(product_name: str, timeline: str = "30d") -> dict:
    """POST to the ADK backend to start a new analysis pipeline."""
    message = (
        f"Run full product intelligence pipeline for product='{product_name}', "
        f"timeline='{timeline}'. Determine brand and category yourself from what you find "
        f"(prefer Amazon and Flipkart listings) — do not ask the user for them."
    )
    resp = requests.post(
        f"{BACKEND_URL}/run",
        json={"message": message},
        # A full run is launch -> spec -> review -> report, each a real LLM turn;
        # launch_agent alone requires >=2 search rounds per its own skill rules, and
        # search now goes over the network to the A2A search service rather than
        # in-process. 5 minutes was observed to be too tight even for a successful run.
        timeout=900,
    )
    resp.raise_for_status()
    return resp.json()


# ── Firestore reads ────────────────────────────────────────────────────────────

def get_products(category: str = "") -> list[dict]:
    db = _firestore_client()
    col = db.collection("products")
    q = col.where("category", "==", category) if category else col
    docs = [{"id": d.id, **d.to_dict()} for d in q.stream()]
    # Sort in Python so products with null launch_date are not silently excluded
    # (Firestore's order_by drops documents where the sorted field is null).
    return sorted(docs, key=lambda p: p.get("launch_date") or "", reverse=True)


def get_product(product_id: str) -> dict | None:
    doc = _firestore_client().collection("products").document(product_id).get()
    return {"id": doc.id, **doc.to_dict()} if doc.exists else None


def get_spec(product_id: str) -> dict | None:
    doc = _firestore_client().collection("specifications").document(product_id).get()
    return doc.to_dict() if doc.exists else None


def get_reports(product_id: str = "", report_type: str = "") -> list[dict]:
    db = _firestore_client()
    q = db.collection("reports")
    if product_id:
        q = q.where("product_id", "==", product_id)
    if report_type:
        q = q.where("report_type", "==", report_type)
    return [{"id": d.id, **d.to_dict()} for d in q.stream()]


def get_executive_reports() -> list[dict]:
    """Return all executive reports (markdown format)."""
    reports = get_reports(report_type="executive")
    return [r for r in reports if r.get("format") == "markdown"]


def get_sentiment_report(product_id: str) -> dict | None:
    # Reports now use stable doc IDs: {product_id}_{report_type}_{fmt}
    doc = _firestore_client().collection("reports").document(
        f"{product_id}_sentiment_json"
    ).get()
    if not doc.exists:
        return None
    try:
        return json.loads(doc.to_dict().get("content", "{}"))
    except Exception:
        return None


def get_comparison_report(product_id: str) -> dict | None:
    # Reports now use stable doc IDs: {product_id}_{report_type}_{fmt}
    doc = _firestore_client().collection("reports").document(
        f"{product_id}_competitor_comparison_json"
    ).get()
    if not doc.exists:
        return None
    try:
        return json.loads(doc.to_dict().get("content", "{}"))
    except Exception:
        return None


# ── Dashboard stats ────────────────────────────────────────────────────────────

def get_dashboard_stats() -> dict[str, Any]:
    """Aggregate stats for the dashboard overview."""
    products = get_products()
    all_reports = get_reports()

    sentiment_scores = []
    for r in all_reports:
        if r.get("report_type") == "sentiment":
            try:
                data = json.loads(r.get("content", "{}"))
                score = data.get("sentiment_score")
                if isinstance(score, float) or (isinstance(score, int) and not isinstance(score, bool)):
                    sentiment_scores.append(float(score))
            except Exception:
                pass

    categories = list({p.get("category", "Unknown") for p in products})

    return {
        "total_products": len(products),
        "total_reports": len([r for r in all_reports if r.get("format") == "markdown"]),
        "avg_sentiment": round(sum(sentiment_scores) / len(sentiment_scores), 2) if sentiment_scores else None,
        "categories": categories,
        "recent_products": products[:5],
    }
