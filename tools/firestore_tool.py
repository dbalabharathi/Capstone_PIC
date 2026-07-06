"""
ADK tools for Firestore.
Agents call these to persist and retrieve structured data.
"""
import json
from infra import firestore as fs
from tools.tracing import traced_tool


@traced_tool
def save_product(name: str, brand: str, category: str, launch_date: str, source_url: str) -> str:
    """
    Save a discovered product to Firestore.

    Args:
        name:        Product name.
        brand:       Brand name.
        category:    Product category (e.g. 'IP Camera').
        launch_date: ISO-8601 date string or empty string if unknown.
        source_url:  Source URL or empty string.

    Returns:
        Firestore document id.
    """
    return fs.save_product({
        "name": name,
        "brand": brand,
        "category": category,
        "launch_date": launch_date or None,
        "source_url": source_url or None,
    })


@traced_tool
def get_product(product_id: str) -> str:
    """
    Retrieve a product from Firestore by document id.

    Returns:
        JSON string of the product document, or '{}' if not found.
    """
    doc = fs.get_product(product_id)
    return json.dumps(doc or {})


@traced_tool
def list_products(category: str = "") -> str:
    """
    List all products, optionally filtered by category.

    Returns:
        JSON array string of product documents.
    """
    return json.dumps(fs.list_products(category or None))


@traced_tool
def save_spec(product_id: str, spec_json: str) -> str:
    """
    Save extracted specifications to Firestore.

    Args:
        product_id: Firestore product document id.
        spec_json:  JSON string of the spec dict.

    Returns:
        The product_id on success.
    """
    try:
        spec = json.loads(spec_json)
    except json.JSONDecodeError as exc:
        return f"ERROR: spec_json is not valid JSON — {exc}"
    return fs.save_spec(product_id, spec)


@traced_tool
def get_spec(product_id: str) -> str:
    """
    Retrieve specifications for a product.

    Returns:
        JSON string of the spec document, or '{}' if not found.
    """
    return json.dumps(fs.get_spec(product_id) or {})


@traced_tool
def save_report(product_id: str, report_type: str, fmt: str, content: str) -> str:
    """
    Save a generated report to Firestore.

    Args:
        product_id:  Firestore product document id.
        report_type: One of: executive, sentiment, competitor_comparison.
        fmt:         'markdown' or 'json'.
        content:     Report content string.

    Returns:
        Firestore report document id.
    """
    return fs.save_report(product_id, report_type, fmt, content)


@traced_tool
def list_reports(product_id: str) -> str:
    """
    List all reports for a product.

    Returns:
        JSON array string of report documents.
    """
    return json.dumps(fs.list_reports(product_id))
