"""
Product Intelligence Copilot — Streamlit UI entry point.

Run locally:
  streamlit run ui/app.py

Environment variables required:
  GCP_PROJECT_ID   — your GCP project
  PIC_BACKEND_URL  — ADK backend URL (default: http://localhost:8000)
"""
import sys
import pathlib

# Add the project root to sys.path so `from ui.xxx import` works in all pages.
_root = pathlib.Path(__file__).parent.parent
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

# Load .env so GCP_PROJECT_ID and friends are available in the Streamlit process.
try:
    from dotenv import load_dotenv
    load_dotenv(_root / ".env")
except ImportError:
    pass

import streamlit as st

st.set_page_config(
    page_title="Product Intelligence Copilot",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Sidebar brand ──────────────────────────────────────────────────────────────
st.sidebar.title("🔍 PIC")
st.sidebar.caption("Product Intelligence Copilot")
st.sidebar.divider()
st.sidebar.page_link("pages/1_Dashboard.py",     label="Dashboard",     icon="📊")
st.sidebar.page_link("pages/2_Run_Analysis.py",  label="Run Analysis",  icon="▶️")
st.sidebar.page_link("pages/3_Reports.py",       label="Reports",       icon="📄")
st.sidebar.page_link("pages/4_Comparisons.py",   label="Comparisons",   icon="⚖️")
st.sidebar.page_link("pages/5_Products.py",      label="Products",      icon="📦")

# ── Home content ───────────────────────────────────────────────────────────────
st.title("Product Intelligence Copilot")
st.markdown(
    """
    A **multi-agent AI system** for competitor analysis, review mining, and executive reporting.

    | Capability | Description |
    |---|---|
    | 🚀 **Launch Discovery** | Discover newly launched products by category and brand |
    | 🔧 **Spec Extraction** | Extract structured specifications with zero hallucination |
    | 💬 **Review Intelligence** | Mine customer sentiment, themes, and complaints |
    | ⚖️ **Competitive Analysis** | Feature gap matrix with actionable recommendations |
    | 📄 **Executive Reports** | Markdown + JSON reports ready for stakeholders |

    Use the sidebar to navigate or click **Run Analysis** to start a new pipeline.
    """
)

st.info("Select a page from the sidebar to get started.", icon="👈")
