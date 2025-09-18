"""
Metrics components for the AI Meeting Minutes Tracker.
Provides reusable metric cards and visualizations.
"""

import streamlit as st
from typing import List, Dict, Any


def render_metrics_cards(metrics: List[Dict[str, Any]]):
    """
    Render metrics cards in a row.

    Args:
        metrics: List of metric dictionaries with keys:
            - title: Title of the metric
            - value: Value to display
            - delta: Optional delta value
            - delta_description: Optional delta description
    """
    cols = st.columns(len(metrics))

    for i, metric in enumerate(metrics):
        with cols[i]:
            with st.container():
                st.markdown(
                    f"""
                    <div class="metric-card">
                        <h4 style="margin: 0; color: #777;">{metric["title"]}</h4>
                        <div style="font-size: 2rem; font-weight: bold; margin: 10px 0;">
                            {metric["value"]}
                        </div>
                        <div style="font-size: 0.8rem; color: {'green' if metric.get('delta', 0) >= 0 else 'red'};">
                            {"▲" if metric.get('delta', 0) >= 0 else "▼"} {abs(metric.get('delta', 0))}% {metric.get('delta_description', '')}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )


def render_progress_bar(title: str, value: float, target: float, color: str = "blue"):
    """
    Render a progress bar with title and value.

    Args:
        title: Title of the progress bar
        value: Current value
        target: Target value
        color: Color of the progress bar
    """
    progress = min(value / target, 1.0) if target > 0 else 0

    st.markdown(f"**{title}**")
    st.progress(progress)
    st.markdown(f"{value} / {target}")


def render_kpi_card(
    title: str, value: Any, previous_value: Any = None, trend: str = None
):
    """
    Render a KPI card with optional trend indicator.

    Args:
        title: Title of the KPI
        value: Current value
        previous_value: Previous value for comparison
        trend: Trend indicator ('up', 'down', 'stable')
    """
    trend_color = {"up": "green", "down": "red", "stable": "gray"}.get(trend, "gray")

    trend_icon = {"up": "↑", "down": "↓", "stable": "→"}.get(trend, "")

    st.markdown(
        f"""
        <div style="border: 1px solid #ddd; border-radius: 5px; padding: 10px; margin-bottom: 10px;">
            <h4 style="margin: 0; color: #777;">{title}</h4>
            <div style="font-size: 1.5rem; font-weight: bold; margin: 10px 0;">
                {value}
            </div>
            <div style="font-size: 0.8rem; color: {trend_color};">
                {trend_icon} {previous_value if previous_value is not None else ''}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
