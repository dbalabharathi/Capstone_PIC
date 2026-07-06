"""
Firestore client — replaces SQLite.
Collections:
  products        — discovered products
  specifications  — extracted specs per product
  reports         — generated reports (all types)
"""
from __future__ import annotations

import hashlib
import os
from datetime import datetime, timezone
from typing import Any

from google.cloud import firestore

_client: firestore.Client | None = None


def get_client() -> firestore.Client:
    global _client
    if _client is None:
        project = os.environ.get("GCP_PROJECT_ID")
        if not project:
            raise RuntimeError("GCP_PROJECT_ID is not set. Add it to your .env file.")
        _client = firestore.Client(project=project)
    return _client


# ── products ──────────────────────────────────────────────────────────────────

def _product_doc_id(name: str, brand: str) -> str:
    """Deterministic doc ID so concurrent save_product calls for the same product are idempotent."""
    key = f"{name.lower().strip()}:{brand.lower().strip()}"
    return hashlib.sha256(key.encode()).hexdigest()[:20]


def save_product(data: dict) -> str:
    """
    Upsert a product by (name, brand) using a deterministic document ID.
    Concurrent calls with the same (name, brand) are safe — Firestore's set() is atomic.
    Returns the document id.
    """
    doc_id = _product_doc_id(data["name"], data["brand"])
    get_client().collection("products").document(doc_id).set(data, merge=True)
    return doc_id


def get_product(product_id: str) -> dict | None:
    doc = get_client().collection("products").document(product_id).get()
    return doc.to_dict() if doc.exists else None


def list_products(category: str | None = None) -> list[dict]:
    col = get_client().collection("products")
    query = col.where("category", "==", category) if category else col
    return [{"id": d.id, **d.to_dict()} for d in query.stream()]


# ── specifications ─────────────────────────────────────────────────────────────

def save_spec(product_id: str, spec: dict) -> str:
    db = get_client()
    ref = db.collection("specifications").document(product_id)
    ref.set({"product_id": product_id, **spec}, merge=True)
    return product_id


def get_spec(product_id: str) -> dict | None:
    doc = get_client().collection("specifications").document(product_id).get()
    return doc.to_dict() if doc.exists else None


# ── reports ───────────────────────────────────────────────────────────────────

def _report_doc_id(product_id: str, report_type: str, fmt: str) -> str:
    """Stable doc ID so re-running the pipeline overwrites the previous report."""
    return f"{product_id}_{report_type}_{fmt}"


def save_report(product_id: str, report_type: str, fmt: str, content: str) -> str:
    """
    Upsert a report using a stable document ID (product_id + report_type + fmt).
    Re-running the pipeline overwrites the previous report instead of accumulating duplicates.
    Returns the document id.
    """
    doc_id = _report_doc_id(product_id, report_type, fmt)
    get_client().collection("reports").document(doc_id).set({
        "product_id": product_id,
        "report_type": report_type,
        "format": fmt,
        "content": content,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    })
    return doc_id


def list_reports(product_id: str) -> list[dict]:
    docs = (
        get_client().collection("reports")
        .where("product_id", "==", product_id)
        .stream()
    )
    return [{"id": d.id, **d.to_dict()} for d in docs]
