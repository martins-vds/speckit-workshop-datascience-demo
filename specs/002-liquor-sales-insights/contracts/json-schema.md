# Contract: JSON Output Schema

**Feature**: `002-liquor-sales-insights` | **Date**: 2026-06-03

## File Path

`output/insights_<YEAR>.json`

## Encoding

UTF-8, pretty-printed with indent=2, no trailing newline required.

## Schema

```json
{
  "year": 2020,
  "generated_at": "2026-06-03T14:30:00",
  "summary": {
    "total_rows": 10,
    "total_revenue": 1221.07,
    "quality_flagged_rows": 2,
    "date_range": {
      "start": "2020-01-08",
      "end": "2020-12-24"
    }
  },
  "top_sellers": [
    {
      "item_description": "CROWN ROYAL",
      "total_revenue": 459.12,
      "bottles_sold": 24,
      "pct_of_total": 37.60
    }
  ],
  "top_counties": [
    {
      "county": "POLK",
      "total_revenue": 164.25,
      "store_count": 3
    }
  ],
  "monthly_trend": [
    {
      "month": "January",
      "total_revenue": 0.0,
      "total_bottles": 6,
      "transaction_count": 1
    }
  ],
  "quality_summary": {
    "null_sale_dollars": 1,
    "zero_sale_dollars": 0,
    "negative_sale_dollars": 1,
    "total_flagged": 2
  }
}
```

## Field Types and Constraints

| Path                                    | Type   | Constraints                                       |
| --------------------------------------- | ------ | ------------------------------------------------- |
| `year`                                  | int    | 4-digit year                                      |
| `generated_at`                          | string | ISO 8601 datetime (local time, no timezone)       |
| `summary.total_rows`                    | int    | ≥ 0                                               |
| `summary.total_revenue`                 | float  | May be negative if negative sale_dollars dominate |
| `summary.quality_flagged_rows`          | int    | ≥ 0                                               |
| `summary.date_range.start`              | string | `YYYY-MM-DD` format                               |
| `summary.date_range.end`                | string | `YYYY-MM-DD` format                               |
| `top_sellers`                           | array  | 0–10 elements                                     |
| `top_sellers[].item_description`        | string | Non-empty                                         |
| `top_sellers[].total_revenue`           | float  | > 0 (filtered to non-null sale_dollars)           |
| `top_sellers[].bottles_sold`            | int    | ≥ 0                                               |
| `top_sellers[].pct_of_total`            | float  | 0.0–100.0, rounded to 2 decimal places            |
| `top_counties`                          | array  | 0–10 elements                                     |
| `top_counties[].county`                 | string | Non-empty                                         |
| `top_counties[].total_revenue`          | float  | > 0                                               |
| `top_counties[].store_count`            | int    | ≥ 1                                               |
| `monthly_trend`                         | array  | 1–12 elements, ordered by calendar month          |
| `monthly_trend[].month`                 | string | Full month name (e.g., "January")                 |
| `monthly_trend[].total_revenue`         | float  | May include NULL sale_dollars as 0 via COALESCE   |
| `monthly_trend[].total_bottles`         | int    | ≥ 0                                               |
| `monthly_trend[].transaction_count`     | int    | ≥ 1                                               |
| `quality_summary.null_sale_dollars`     | int    | ≥ 0                                               |
| `quality_summary.zero_sale_dollars`     | int    | ≥ 0                                               |
| `quality_summary.negative_sale_dollars` | int    | ≥ 0                                               |
| `quality_summary.total_flagged`         | int    | Sum of above three                                |

## Validation Rules

1. `top_sellers` array length ≤ 10
2. `top_counties` array length ≤ 10
3. `monthly_trend` array length ≤ 12 and ordered by calendar month
4. `quality_summary.total_flagged` = `null_sale_dollars` + `zero_sale_dollars` + `negative_sale_dollars`
5. All required keys must be present (no optional keys)
