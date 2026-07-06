"""
Report viewer — renders a Markdown executive report with a download button.
"""
import streamlit as st


def report_viewer(report: dict) -> None:
    """
    Render a single executive report.

    Args:
        report: Firestore report doc with keys: content (markdown), product_id, generated_at
    """
    product_id = report.get("product_id", "unknown")
    generated_at = report.get("generated_at", "")

    with st.container(border=True):
        cols = st.columns([6, 1])
        with cols[0]:
            st.caption(f"Product: `{product_id}` · Generated: {generated_at[:19] if generated_at else 'N/A'}")
        with cols[1]:
            content = report.get("content", "")
            st.download_button(
                label="⬇ MD",
                data=content,
                file_name=f"report_{product_id}.md",
                mime="text/markdown",
                key=f"dl_{report.get('id', product_id)}",
            )
        st.markdown(content)


def report_list(reports: list[dict]) -> None:
    """Render an expandable list of executive reports."""
    if not reports:
        st.info("No reports found. Run an analysis first.")
        return

    for report in reports:
        product_id = report.get("product_id", "unknown")
        generated_at = (report.get("generated_at") or "")[:19]
        label = f"📄 {product_id} — {generated_at}"

        with st.expander(label, expanded=False):
            report_viewer(report)
