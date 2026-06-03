"""Plotly chart generation for year insights."""

from __future__ import annotations

import plotly.graph_objects as go
from plotly.subplots import make_subplots


def generate_charts(
    monthly_trend: list[dict],
    top_sellers: list[dict],
    year: int,
    output_path: str,
) -> None:
    """Create a 2-row subplot HTML chart and write to output_path."""
    fig = make_subplots(
        rows=2,
        cols=1,
        subplot_titles=[
            f"Monthly Revenue \u2014 {year}",
            f"Top 10 Items by Revenue \u2014 {year}",
        ],
        vertical_spacing=0.18,
    )

    # Chart 1: Monthly revenue bar chart
    months = [entry["month"] for entry in monthly_trend]
    revenues = [entry["total_revenue"] for entry in monthly_trend]

    fig.add_trace(
        go.Bar(x=months, y=revenues, name="Monthly Revenue"),
        row=1,
        col=1,
    )

    # Chart 2: Top 10 items horizontal bar chart (highest revenue at top)
    items = [entry["item_description"] for entry in reversed(top_sellers)]
    item_revenues = [entry["total_revenue"] for entry in reversed(top_sellers)]

    fig.add_trace(
        go.Bar(
            x=item_revenues,
            y=items,
            orientation="h",
            name="Item Revenue",
        ),
        row=2,
        col=1,
    )

    fig.update_layout(height=800, showlegend=False)

    fig.write_html(output_path, include_plotlyjs=True, full_html=True)
