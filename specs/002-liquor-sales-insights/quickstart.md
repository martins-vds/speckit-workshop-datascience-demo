# Quickstart: Liquor Sales Insights

**Feature**: `002-liquor-sales-insights` | **Date**: 2026-06-03

## Prerequisites

- Python ≥ 3.11
- The pipeline package installed (`pip install -e .`)
- Data already ingested for at least one year (e.g., `pipeline ingest --year 2020`)

## Install New Dependency

```bash
pip install -e .
```

This will install `plotly` (added to `pyproject.toml` dependencies).

## Generate Insights

```bash
pipeline insights --year 2020
```

Expected output:

```
Insights generated for 2020.
  JSON report:   output/insights_2020.json
  HTML charts:   output/charts_2020.html
  Total rows:    <number>
  Total revenue: $<amount>
  Top item:      <item name>
```

## View the JSON Report

```bash
cat output/insights_2020.json | python3 -m json.tool
```

Or open `output/insights_2020.json` in any text editor.

## View the Charts

Open `output/charts_2020.html` in a browser:

```bash
# Linux
xdg-open output/charts_2020.html

# macOS
open output/charts_2020.html
```

The charts are fully interactive — hover for values, zoom, and pan.

## Error Scenarios

```bash
# No data ingested for the year
pipeline insights --year 2019
# Error: no data for 2019. Run 'pipeline ingest --year 2019' first.
# Exit code: 1

# Invalid year
pipeline insights --year abc
# Error: Invalid year 'abc'. Expected a 4-digit year (e.g., 2024).
# Exit code: 2
```

## Run Tests

```bash
python3 -m pytest tests/ -v
```
