"""
Comparisons — select two products and display the feature comparison matrix.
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

st.set_page_config(page_title="Comparisons · PIC", page_icon="⚖️", layout="wide")
st.title("⚖️ Competitive Comparisons")

from ui.api_client import get_products, get_spec, get_comparison_report
from ui.components.comparison_table import comparison_table, gap_and_recommendations
from ui.components.sentiment_gauge import sentiment_gauge
from infra.spec_schema import spec_fields_for

# ── Load products ──────────────────────────────────────────────────────────────
with st.spinner("Loading products..."):
    try:
        products = get_products()
    except Exception as exc:
        st.error(f"Could not load products: {exc}")
        st.stop()

if len(products) < 2:
    st.info("At least 2 products are needed for a comparison. Run an analysis first.")
    st.stop()

product_map = {f"{p.get('name', '')} ({p.get('brand', '')})": p["id"] for p in products}
labels = list(product_map.keys())

# ── Product selectors ──────────────────────────────────────────────────────────
col1, col2 = st.columns(2)
with col1:
    our_label = st.selectbox("🟢 Our Product", labels, index=0)
with col2:
    comp_options = [l for l in labels if l != our_label]
    comp_label = st.selectbox("🔴 Competitor", comp_options, index=0)

our_id   = product_map[our_label]
comp_id  = product_map[comp_label]

our_category = next((p.get("category", "") for p in products if p["id"] == our_id), "")
SPEC_FIELDS = spec_fields_for(our_category)

# ── Load specs and existing comparison ────────────────────────────────────────
with st.spinner("Loading comparison data..."):
    our_spec  = get_spec(our_id)  or {}
    comp_spec = get_spec(comp_id) or {}
    saved_comparison = get_comparison_report(our_id)

# ── Spec side-by-side ─────────────────────────────────────────────────────────
st.divider()
st.subheader("Specification Overview")

spec_col1, spec_col2 = st.columns(2)

with spec_col1:
    st.markdown(f"**{our_label}**")
    for f in SPEC_FIELDS:
        val = our_spec.get(f, "unknown")
        icon = "✅" if val != "unknown" else "—"
        st.markdown(f"- **{f.upper()}**: {icon} `{val}`")

with spec_col2:
    st.markdown(f"**{comp_label}**")
    for f in SPEC_FIELDS:
        val = comp_spec.get(f, "unknown")
        icon = "✅" if val != "unknown" else "—"
        st.markdown(f"- **{f.upper()}**: {icon} `{val}`")

# ── Comparison matrix ─────────────────────────────────────────────────────────
st.divider()
st.subheader("Feature Comparison Matrix")

if saved_comparison:
    our_name  = saved_comparison.get("our_product",  our_label.split(" (")[0])
    comp_name = saved_comparison.get("competitor",    comp_label.split(" (")[0])
    comparison_table(
        saved_comparison.get("comparison_matrix", {}),
        our_name=our_name,
        their_name=comp_name,
    )
    st.divider()
    gap_and_recommendations(saved_comparison)
else:
    st.info(
        "No saved comparison found for this pair. "
        "Run an analysis including both products to generate one.",
        icon="ℹ️",
    )

    # Live on-demand comparison (no LLM — just show spec diff)
    if our_spec and comp_spec:
        st.subheader("Quick Spec Diff")
        matrix = {}
        for f in SPEC_FIELDS:
            ours   = our_spec.get(f, "unknown")
            theirs = comp_spec.get(f, "unknown")
            if ours == "unknown" and theirs == "unknown":
                winner = "tie"
            elif ours == "unknown":
                winner = "theirs"
            elif theirs == "unknown":
                winner = "ours"
            else:
                winner = "tie"
            matrix[f] = {"ours": ours, "theirs": theirs, "winner": winner}

        comparison_table(
            matrix,
            our_name=our_label.split(" (")[0],
            their_name=comp_label.split(" (")[0],
        )
