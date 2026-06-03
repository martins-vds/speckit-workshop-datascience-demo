# Contract: DuckDB Queries

**Feature**: `002-liquor-sales-insights` | **Date**: 2026-06-03

All queries are parameterised with `?` for the year value. All queries operate on the existing `sales` table. No writes.

## Q1: Summary Statistics

```sql
SELECT
    COUNT(*) AS total_rows,
    COALESCE(SUM(sale_dollars), 0) AS total_revenue,
    COUNT(*) FILTER (WHERE _quality_flag = TRUE) AS quality_flagged_rows,
    MIN(date)::DATE AS date_start,
    MAX(date)::DATE AS date_end
FROM sales
WHERE year(date) = ?;
```

**Returns**: Single row. If no data exists, `total_rows` = 0 (caller checks and exits with code 1).

## Q2: Top 10 Items by Revenue

```sql
SELECT
    im_desc AS item_description,
    SUM(sale_dollars) AS total_revenue,
    SUM(sale_bottles) AS bottles_sold
FROM sales
WHERE year(date) = ?
    AND sale_dollars IS NOT NULL
GROUP BY im_desc
ORDER BY total_revenue DESC
LIMIT 10;
```

**Returns**: Up to 10 rows. `pct_of_total` is computed in Python using the `total_revenue` from Q1.

## Q3: Top 10 Counties by Revenue

```sql
SELECT
    county,
    SUM(sale_dollars) AS total_revenue,
    COUNT(DISTINCT store) AS store_count
FROM sales
WHERE year(date) = ?
    AND sale_dollars IS NOT NULL
GROUP BY county
ORDER BY total_revenue DESC
LIMIT 10;
```

**Returns**: Up to 10 rows.

## Q4: Monthly Trend

```sql
SELECT
    MONTHNAME(date) AS month,
    MONTH(date) AS month_num,
    SUM(sale_dollars) AS total_revenue,
    SUM(sale_bottles) AS total_bottles,
    COUNT(*) AS transaction_count
FROM sales
WHERE year(date) = ?
GROUP BY MONTHNAME(date), MONTH(date)
ORDER BY month_num;
```

**Returns**: Up to 12 rows, ordered chronologically. `month_num` is used for ordering only — not included in output.

## Q5: Quality Breakdown

```sql
SELECT
    COUNT(*) FILTER (WHERE sale_dollars IS NULL) AS null_sale_dollars,
    COUNT(*) FILTER (WHERE sale_dollars = 0) AS zero_sale_dollars,
    COUNT(*) FILTER (WHERE sale_dollars < 0) AS negative_sale_dollars
FROM sales
WHERE year(date) = ?;
```

**Returns**: Single row. `total_flagged` = sum of the three counts (computed in Python).

## Q0: Year Existence Check

```sql
SELECT COUNT(*) AS cnt FROM sales WHERE year(date) = ?;
```

**Note**: This is effectively the `total_rows` from Q1. In implementation, Q1 is executed first and `total_rows = 0` triggers the early exit. No separate query needed.
