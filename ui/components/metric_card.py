"""Metric card — renders a stat tile with label, value, and optional delta."""
import streamlit as st


def metric_card(label: str, value: str, delta: str = "", help: str = "") -> None:
    st.metric(label=label, value=value, delta=delta or None, help=help or None)


def metric_row(metrics: list[dict]) -> None:
    """
    Render a horizontal row of metric cards.

    Each dict: { label, value, delta (opt), help (opt) }
    """
    cols = st.columns(len(metrics))
    for col, m in zip(cols, metrics):
        with col:
            metric_card(
                label=m["label"],
                value=str(m["value"]),
                delta=m.get("delta", ""),
                help=m.get("help", ""),
            )
