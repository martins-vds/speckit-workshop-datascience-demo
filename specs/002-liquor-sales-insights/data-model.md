# Data Model: Liquor Sales Insights

**Feature**: `002-liquor-sales-insights` | **Date**: 2026-06-03

## Overview

This feature performs **read-only** queries against the existing `sales` table (defined in feature 001). No new tables are created. The data model here describes the **output structures** produced by the insights command.

## Source Table (existing, read-only)

The `sales` table schema is defined in `specs/001-liquor-sales-ingest/data-model.md`. Key columns used by insights queries:

| Column          | Type      | Usage in Insights                                               |
| --------------- | --------- | --------------------------------------------------------------- |
| `date`          | TIMESTAMP | Year filtering (`year(date) = ?`), month extraction, date range |
| `sale_dollars`  | DOUBLE    | Revenue aggregation, quality breakdown                          |
| `sale_bottles`  | INTEGER   | Bottles sold aggregation                                        |
| `im_desc`       | VARCHAR   | Item description for top sellers                                |
| `county`        | VARCHAR   | County name for top counties                                    |
| `store`         | VARCHAR   | Store count (COUNT DISTINCT)                                    |
| `_quality_flag` | BOOLEAN   | Quality issue count                                             |

## Output Entities

### InsightsReport (JSON root object)

The top-level JSON object written to `output/insights_<YEAR>.json`.

| Field             | Type              | Description                             |
| ----------------- | ----------------- | --------------------------------------- |
| `year`            | int               | The year analysed                       |
| `generated_at`    | string (ISO 8601) | Timestamp when the report was generated |
| `summary`         | Summary           | Aggregate statistics                    |
| `top_sellers`     | list[TopSeller]   | Top 10 items by revenue                 |
| `top_counties`    | list[TopCounty]   | Top 10 counties by revenue              |
| `monthly_trend`   | list[MonthEntry]  | Per-month aggregations                  |
| `quality_summary` | QualitySummary    | Breakdown of quality issues             |

### Summary

| Field                  | Type   | Description                                                  |
| ---------------------- | ------ | ------------------------------------------------------------ |
| `total_rows`           | int    | Total number of rows for the year                            |
| `total_revenue`        | float  | SUM(sale_dollars) — includes negative values, excludes NULLs |
| `quality_flagged_rows` | int    | COUNT where `_quality_flag = TRUE`                           |
| `date_range`           | object | `{"start": "YYYY-MM-DD", "end": "YYYY-MM-DD"}`               |

### TopSeller

| Field              | Type   | Description                                    |
| ------------------ | ------ | ---------------------------------------------- |
| `item_description` | string | Value of `im_desc`                             |
| `total_revenue`    | float  | SUM(sale_dollars) for this item                |
| `bottles_sold`     | int    | SUM(sale_bottles) for this item                |
| `pct_of_total`     | float  | Percentage of year's total revenue (0.0–100.0) |

### TopCounty

| Field           | Type   | Description                          |
| --------------- | ------ | ------------------------------------ |
| `county`        | string | County name                          |
| `total_revenue` | float  | SUM(sale_dollars) for this county    |
| `store_count`   | int    | COUNT(DISTINCT store) in this county |

### MonthEntry

| Field               | Type   | Description                       |
| ------------------- | ------ | --------------------------------- |
| `month`             | string | Full month name (e.g., "January") |
| `total_revenue`     | float  | SUM(sale_dollars) for this month  |
| `total_bottles`     | int    | SUM(sale_bottles) for this month  |
| `transaction_count` | int    | COUNT(*) for this month           |

### QualitySummary

| Field                   | Type | Description                      |
| ----------------------- | ---- | -------------------------------- |
| `null_sale_dollars`     | int  | COUNT where sale_dollars IS NULL |
| `zero_sale_dollars`     | int  | COUNT where sale_dollars = 0     |
| `negative_sale_dollars` | int  | COUNT where sale_dollars < 0     |
| `total_flagged`         | int  | Sum of the above three counts    |

## Relationships

```
InsightsReport
├── Summary (1:1)
├── TopSeller (1:N, max 10)
├── TopCounty (1:N, max 10)
├── MonthEntry (1:N, max 12)
└── QualitySummary (1:1)
```

All entities are derived from the `sales` table via SQL aggregation. No joins, no additional tables.
