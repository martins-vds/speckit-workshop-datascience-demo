# Contract: Plotly Charts

**Feature**: `002-liquor-sales-insights` | **Date**: 2026-06-03

## File Path

`output/charts_<YEAR>.html`

## Generation Method

```python
import plotly.graph_objects as go
from plotly.subplots import make_subplots

fig = make_subplots(rows=2, cols=1, ...)
fig.write_html(path, include_plotlyjs=True, full_html=True)
```

- `include_plotlyjs=True`: Embeds the full Plotly.js library in the HTML (self-contained, no CDN).
- `full_html=True`: Generates a complete HTML document with `<html>`, `<head>`, `<body>` tags.

## Subplot Layout

| Position     | Chart Type                                         | Title                              | Data Source                            |
| ------------ | -------------------------------------------------- | ---------------------------------- | -------------------------------------- |
| Row 1, Col 1 | Vertical bar chart (`go.Bar`)                      | "Monthly Revenue — {YEAR}"         | `monthly_trend` from insights query Q4 |
| Row 2, Col 1 | Horizontal bar chart (`go.Bar`, `orientation='h'`) | "Top 10 Items by Revenue — {YEAR}" | `top_sellers` from insights query Q2   |

### Chart 1: Monthly Revenue Trend

- **X-axis**: Month names (ordered chronologically: January → December)
- **Y-axis**: Total revenue in USD
- **Bar color**: Implementation choice (any reasonable colour)
- **Data**: One bar per month present in the data

### Chart 2: Top 10 Items by Revenue

- **X-axis**: Total revenue in USD
- **Y-axis**: Item descriptions (im_desc)
- **Orientation**: Horizontal (`orientation='h'`)
- **Order**: Highest revenue at the top (reversed y-axis)
- **Bar color**: Implementation choice (any reasonable colour)
- **Data**: Up to 10 bars

## Figure Configuration

- `subplot_titles`: `["Monthly Revenue — {YEAR}", "Top 10 Items by Revenue — {YEAR}"]`
- `vertical_spacing`: Sufficient to avoid overlap (≥ 0.15)
- `height`: Sufficient to display both charts readably (≥ 800px)

## Constraints

- The HTML file MUST be viewable offline (no external resources).
- The file MUST contain exactly two charts in one HTML document.
- Charts MUST be interactive (Plotly's default hover/zoom/pan).
