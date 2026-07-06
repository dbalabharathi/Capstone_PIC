"""
Dashboard — overview stats and recent activity.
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

st.set_page_config(page_title="Dashboard · PIC", page_icon="📊", layout="wide")
st.title("📊 Dashboard")

from ui.api_client import get_dashboard_stats
from ui.components.metric_card import metric_row
from ui.components.sentiment_gauge import sentiment_gauge

with st.spinner("Loading stats..."):
    try:
        stats = get_dashboard_stats()
    except Exception as exc:
        st.error(f"Could not connect to Firestore: {exc}")
        st.stop()

# ── KPI row ────────────────────────────────────────────────────────────────────
metric_row([
    {"label": "Products Analysed",   "value": stats["total_products"]},
    {"label": "Reports Generated",   "value": stats["total_reports"]},
    {
        "label": "Avg Sentiment",
        "value": f"{int(stats['avg_sentiment'] * 100)}%" if stats["avg_sentiment"] else "N/A",
        "help": "Average sentiment score across all reviewed products (0–100%)",
    },
    {"label": "Categories Covered",  "value": len(stats["categories"])},
])

st.divider()

# ── Sentiment gauge (if available) ────────────────────────────────────────────
if stats["avg_sentiment"] is not None:
    st.subheader("Portfolio Sentiment")
    sentiment_gauge(stats["avg_sentiment"], label="Average Sentiment Score")
    st.divider()

# ── Recent products ────────────────────────────────────────────────────────────
st.subheader("Recently Discovered Products")
recent = stats.get("recent_products", [])

if not recent:
    st.info("No products yet. Run an analysis to populate the dashboard.")
else:
    import pandas as pd
    df = pd.DataFrame([
        {
            "Name":        p.get("name", ""),
            "Brand":       p.get("brand", ""),
            "Category":    p.get("category", ""),
            "Launch Date": p.get("launch_date") or "N/A",
        }
        for p in recent
    ])
    st.dataframe(df, use_container_width=True, hide_index=True)

# ── Category breakdown ─────────────────────────────────────────────────────────
if stats["categories"]:
    st.subheader("Categories")
    cols = st.columns(len(stats["categories"]))
    icons = {"IP Camera": "📷", "Dashcam": "🚗", "Smartwatch": "⌚", "TWS": "🎧"}
    for col, cat in zip(cols, stats["categories"]):
        with col:
            st.markdown(f"### {icons.get(cat, '📦')}\n**{cat}**")
