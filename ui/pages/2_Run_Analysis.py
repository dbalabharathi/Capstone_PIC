"""
Run Analysis — form to trigger the full PIC pipeline.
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

import json
import re

import streamlit as st


def _parse_pipeline_result(final_response: str) -> dict | None:
    """Best-effort parse of the coordinator's final_response as JSON."""
    if not final_response:
        return None
    cleaned = re.sub(r"^```(?:json)?|```$", "", final_response.strip(), flags=re.MULTILINE).strip()
    try:
        return json.loads(cleaned)
    except (json.JSONDecodeError, TypeError):
        return None


def _is_pipeline_complete(parsed: dict | None) -> bool:
    """A run is only 'complete' if EVERY analysed product reached REPORT.

    Cross-checks `reports_generated`/`report_locations` against `products_analysed`
    by count, not just truthiness — the coordinator has been observed reporting
    `reports_generated: 1` with a nonempty `report_locations` while having analysed
    2+ products (it stopped calling report_agent after the first one), which a
    truthiness-only check would wrongly accept as "complete" and never retry.
    """
    if not parsed or parsed.get("pipeline_status") != "completed":
        return False
    products_analysed = parsed.get("products_analysed") or 0
    if not products_analysed:
        return True
    report_locations = parsed.get("report_locations") or []
    if len(report_locations) < products_analysed:
        return False
    if not parsed.get("reports_generated"):
        return False
    return True


st.set_page_config(page_title="Run Analysis · PIC", page_icon="▶️", layout="wide")
st.title("▶️ Run Analysis")
st.markdown("Configure and launch the full product intelligence pipeline.")

TIMELINES  = {"Last 30 days": "30d", "Last 90 days": "90d",
              "Last 6 months": "180d", "Last year": "365d"}

with st.form("pipeline_form"):
    col1, col2 = st.columns(2)

    with col1:
        product_name = st.text_input(
            "Product Name", placeholder="e.g. boAt Hive Dashcam F1",
            help="Enter the complete product name — brand and category are detected "
                 "automatically from Amazon/Flipkart listings.",
        )
    with col2:
        timeline_label = st.selectbox("Discovery Window", list(TIMELINES.keys()))

    competitor_brand = st.text_input(
        "Competitor Brand (optional)",
        placeholder="e.g. 70mai — leave blank to skip comparison",
    )

    st.divider()
    submitted = st.form_submit_button("🚀 Run Pipeline", type="primary", use_container_width=True)

if submitted:
    if not product_name.strip():
        st.error("Please enter a product name.")
        st.stop()
    st.session_state["run_params"] = {
        "product_name": product_name, "timeline": TIMELINES[timeline_label],
    }
    st.session_state["trigger_run"] = True

MAX_ATTEMPTS = 3  # 1 initial run + up to 2 automatic retries before asking the user

if st.session_state.get("trigger_run"):
    st.session_state["trigger_run"] = False  # consume now so a later retry can re-arm it
    params = st.session_state["run_params"]

    st.info(
        f"Starting pipeline: **{params['product_name']}** · {params['timeline']}",
        icon="⏳",
    )

    from ui.api_client import run_pipeline

    result, parsed, error = None, None, None

    for attempt in range(1, MAX_ATTEMPTS + 1):
        label = f"attempt {attempt}/{MAX_ATTEMPTS}" if attempt > 1 else "this may take 5–10 minutes"
        progress = st.progress(0, text=f"Connecting to agent ({label})...")
        try:
            with st.spinner(f"Running multi-agent pipeline ({label})..."):
                result = run_pipeline(**params)
            progress.progress(100, text=f"Attempt {attempt}/{MAX_ATTEMPTS} finished.")
            parsed = _parse_pipeline_result(result.get("final_response", ""))
            error = None
        except Exception as exc:
            progress.empty()
            error = exc
            parsed = None

        if _is_pipeline_complete(parsed):
            break
        if attempt < MAX_ATTEMPTS and error is None:
            st.caption(f"Attempt {attempt}/{MAX_ATTEMPTS} stopped partway through — retrying automatically...")

    if error is not None:
        st.error(f"Pipeline failed: {error}", icon="❌")
        st.markdown("Make sure the ADK backend is running at `PIC_BACKEND_URL`.")
    elif _is_pipeline_complete(parsed):
        suffix = f" (took {attempt} attempts)" if attempt > 1 else ""
        st.success(f"Pipeline finished successfully — reports generated{suffix}.", icon="✅")
    else:
        st.warning(
            f"The pipeline stopped partway through after {MAX_ATTEMPTS} automatic attempts and "
            "may not have generated reports yet — this can happen on more complex searches. "
            "Progress made so far (discovered products, specs, etc.) is already saved, so "
            "retrying picks up the rest rather than starting over.",
            icon="⚠️",
        )
        if st.button("🔁 Retry same analysis"):
            st.session_state["trigger_run"] = True
            st.rerun()

    if result is not None:
        with st.expander("Agent response", expanded=True):
            st.json(result)
