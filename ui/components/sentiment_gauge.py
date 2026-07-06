"""
Sentiment gauge — renders a coloured progress bar with score label.
Score 0.0 = very negative (red), 1.0 = very positive (green).
"""
import streamlit as st


def _score_to_colour(score: float) -> str:
    if score >= 0.75:
        return "🟢"
    if score >= 0.50:
        return "🟡"
    return "🔴"


def sentiment_gauge(score: float, label: str = "Sentiment Score") -> None:
    """Render a labelled sentiment score bar."""
    icon = _score_to_colour(score)
    pct = int(score * 100)
    st.markdown(f"**{label}** {icon} `{pct}%`")
    st.progress(score)


def sentiment_summary(sentiment: dict) -> None:
    """Render a full sentiment block: score + themes + complaints."""
    score = sentiment.get("score") or sentiment.get("sentiment_score", 0.0)
    sentiment_gauge(float(score))

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**Positive Themes**")
        for theme in sentiment.get("positive_themes", []):
            st.markdown(f"- ✅ {theme}")

    with col2:
        st.markdown("**Negative Themes**")
        for theme in sentiment.get("negative_themes", []):
            st.markdown(f"- ❌ {theme}")

    if sentiment.get("top_complaints"):
        st.markdown("**Top Complaints**")
        for c in sentiment["top_complaints"]:
            st.markdown(f"- ⚠️ {c}")
