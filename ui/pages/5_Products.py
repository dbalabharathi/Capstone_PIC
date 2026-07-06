"""
Products — paginated product catalogue with specs and sentiment per product.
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

st.set_page_config(page_title="Products · PIC", page_icon="📦", layout="wide")
st.title("📦 Product Catalogue")

from ui.api_client import get_products, get_spec, get_sentiment_report
from ui.components.sentiment_gauge import sentiment_gauge
from infra.spec_schema import spec_fields_for

CATEGORIES = ["All", "IP Camera", "Dashcam", "Smartwatch", "TWS"]
PAGE_SIZE  = 10

# ── Sidebar filters ────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("Filters")
    category_filter = st.selectbox("Category", CATEGORIES)
    brand_filter    = st.text_input("Brand", placeholder="e.g. Hikvision")
    search_filter   = st.text_input("Search", placeholder="product name...")

# ── Load & filter ──────────────────────────────────────────────────────────────
with st.spinner("Loading products..."):
    try:
        cat = "" if category_filter == "All" else category_filter
        products = get_products(category=cat)
    except Exception as exc:
        st.error(f"Could not load products: {exc}")
        st.stop()

if brand_filter.strip():
    bf = brand_filter.strip().lower()
    products = [p for p in products if bf in p.get("brand", "").lower()]

if search_filter.strip():
    sf = search_filter.strip().lower()
    products = [p for p in products if sf in p.get("name", "").lower()]

# ── Pagination ─────────────────────────────────────────────────────────────────
total = len(products)
st.caption(f"{total} product(s) found")

if total == 0:
    st.info("No products match your filters. Run an analysis first.")
    st.stop()

total_pages = max(1, (total + PAGE_SIZE - 1) // PAGE_SIZE)
page = st.number_input("Page", min_value=1, max_value=total_pages, value=1, step=1) - 1
page_products = products[page * PAGE_SIZE : (page + 1) * PAGE_SIZE]

st.caption(f"Showing {page * PAGE_SIZE + 1}–{min((page + 1) * PAGE_SIZE, total)} of {total}")
st.divider()

# ── Product cards ──────────────────────────────────────────────────────────────
for product in page_products:
    pid  = product["id"]
    name = product.get("name", "Unknown")
    brand = product.get("brand", "")
    category = product.get("category", "")
    launch_date = product.get("launch_date") or "N/A"
    source_url = product.get("source_url", "")

    with st.expander(f"📦 **{name}** — {brand} · {category}", expanded=False):
        meta_col, spec_col, sentiment_col = st.columns([2, 3, 2])

        # Meta
        with meta_col:
            st.markdown(f"**Brand:** {brand}")
            st.markdown(f"**Category:** {category}")
            st.markdown(f"**Launch Date:** {launch_date}")
            if source_url:
                st.markdown(f"**Source:** [link]({source_url})")

        # Specs
        with spec_col:
            st.markdown("**Specifications**")
            spec = get_spec(pid) or {}
            if spec:
                for f in spec_fields_for(category):
                    val = spec.get(f, "unknown")
                    icon = "✅" if val != "unknown" else "—"
                    st.markdown(f"- **{f.upper()}**: {icon} `{val}`")
            else:
                st.caption("No specifications extracted yet.")

        # Sentiment
        with sentiment_col:
            st.markdown("**Sentiment**")
            sentiment = get_sentiment_report(pid)
            if sentiment:
                score = sentiment.get("sentiment_score") or sentiment.get("score", 0.0)
                sentiment_gauge(float(score))
                reviews = sentiment.get("review_count", 0)
                if reviews:
                    st.caption(f"Based on {reviews} reviews")
            else:
                st.caption("No sentiment data yet.")
