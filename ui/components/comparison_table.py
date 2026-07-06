"""
Comparison table — renders a feature comparison matrix with colour-coded winners.
"""
import streamlit as st
import pandas as pd


WINNER_ICONS = {
    "ours":   "🟢 Ours",
    "theirs": "🔴 Theirs",
    "tie":    "🟡 Tie",
}

WINNER_COLOURS = {
    "ours":   "#d4f1d4",   # light green
    "theirs": "#fddede",   # light red
    "tie":    "#fdf6d4",   # light yellow
}


def comparison_table(matrix: dict, our_name: str = "Ours", their_name: str = "Competitor") -> None:
    """
    Render a styled comparison matrix DataFrame.

    Args:
        matrix: Dict of { feature: { ours, theirs, winner } }
        our_name:   Label for the left column.
        their_name: Label for the right column.
    """
    if not matrix:
        st.info("No comparison data available.")
        return

    rows = []
    for feature, entry in matrix.items():
        rows.append({
            "Feature":     feature.upper(),
            our_name:      entry.get("ours", "unknown"),
            their_name:    entry.get("theirs", "unknown"),
            "Winner":      WINNER_ICONS.get(entry.get("winner", "tie"), "🟡 Tie"),
        })

    df = pd.DataFrame(rows)

    def colour_winner(val: str) -> str:
        for key, icon in WINNER_ICONS.items():
            if val == icon:
                return f"background-color: {WINNER_COLOURS[key]}"
        return ""

    styled = df.style.applymap(colour_winner, subset=["Winner"])
    st.dataframe(styled, use_container_width=True, hide_index=True)


def gap_and_recommendations(comparison: dict) -> None:
    """Render gap analysis and recommendations sections."""
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### Gap Analysis")
        for gap in comparison.get("gap_analysis", []):
            st.markdown(f"- 🔍 {gap}")

    with col2:
        st.markdown("#### Recommendations")
        for rec in comparison.get("recommendations", []):
            st.markdown(f"- 💡 {rec}")
