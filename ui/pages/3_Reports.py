"""
Reports — browse, search, and download executive reports.
"""
import sys, pathlib
_root = pathlib.Path(__file__).parent.parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))
try:
    from dotenv import load_dotenv
    load_dotenv(_root / ".env")
except ImportError:
    pass

import streamlit as st

st.set_page_config(page_title="Reports · PIC", page_icon="📄", layout="wide")
st.title("📄 Executive Reports")

from ui.api_client import get_executive_reports, get_products
from ui.components.report_viewer import report_list

# ── Filters ────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("Filters")
    try:
        products = get_products()
        product_map = {f"{p.get('name', '')} ({p.get('brand', '')})": p["id"] for p in products}
        selected_label = st.selectbox("Filter by Product", ["All"] + list(product_map.keys()))
    except Exception:
        selected_label = "All"
        product_map = {}

    search_query = st.text_input("Search reports", placeholder="keyword...")

# ── Load reports ───────────────────────────────────────────────────────────────
with st.spinner("Loading reports..."):
    try:
        reports = get_executive_reports()
    except Exception as exc:
        st.error(f"Could not load reports: {exc}")
        st.stop()

# ── Filter ─────────────────────────────────────────────────────────────────────
if selected_label != "All" and selected_label in product_map:
    pid = product_map[selected_label]
    reports = [r for r in reports if r.get("product_id") == pid]

if search_query.strip():
    q = search_query.strip().lower()
    reports = [r for r in reports if q in r.get("content", "").lower()]

# ── Display ────────────────────────────────────────────────────────────────────
st.caption(f"{len(reports)} report(s) found")

if not reports:
    st.info("No reports match your filters. Run an analysis to generate reports.")
else:
    # Download all button
    if len(reports) > 1:
        all_content = "\n\n---\n\n".join(r.get("content", "") for r in reports)
        st.download_button(
            "⬇ Download All Reports",
            data=all_content,
            file_name="pic_reports.md",
            mime="text/markdown",
        )
    st.divider()
    report_list(reports)
