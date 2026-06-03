"""DuckDB query functions and JSON report assembly for year insights."""

from __future__ import annotations

import datetime

import duckdb


def query_summary(conn: duckdb.DuckDBPyConnection, year: int) -> dict:
    """Return summary statistics for a year (Q1)."""
    row = conn.execute(
        """
        SELECT
            COUNT(*) AS total_rows,
            COALESCE(SUM(sale_dollars), 0) AS total_revenue,
            COUNT(*) FILTER (WHERE _quality_flag = TRUE) AS quality_flagged_rows,
            MIN(date)::DATE AS date_start,
            MAX(date)::DATE AS date_end
        FROM sales
        WHERE year(date) = ?;
        """,
        [year],
    ).fetchone()

    return {
        "total_rows": row[0],
        "total_revenue": row[1],
        "quality_flagged_rows": row[2],
        "date_range": {
            "start": str(row[3]) if row[3] else None,
            "end": str(row[4]) if row[4] else None,
        },
    }


def query_top_sellers(
    conn: duckdb.DuckDBPyConnection, year: int, total_revenue: float
) -> list[dict]:
    """Return top 10 items by revenue (Q2) with pct_of_total."""
    rows = conn.execute(
        """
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
        """,
        [year],
    ).fetchall()

    result = []
    for r in rows:
        pct = round(r[1] / total_revenue * 100, 2) if total_revenue else 0.0
        result.append(
            {
                "item_description": r[0],
                "total_revenue": r[1],
                "bottles_sold": r[2],
                "pct_of_total": pct,
            }
        )
    return result


def query_top_counties(
    conn: duckdb.DuckDBPyConnection, year: int
) -> list[dict]:
    """Return top 10 counties by revenue (Q3)."""
    rows = conn.execute(
        """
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
        """,
        [year],
    ).fetchall()

    return [
        {"county": r[0], "total_revenue": r[1], "store_count": r[2]}
        for r in rows
    ]


def query_monthly_trend(
    conn: duckdb.DuckDBPyConnection, year: int
) -> list[dict]:
    """Return per-month aggregations ordered chronologically (Q4)."""
    rows = conn.execute(
        """
        SELECT
            MONTHNAME(date) AS month,
            MONTH(date) AS month_num,
            COALESCE(SUM(sale_dollars), 0) AS total_revenue,
            SUM(sale_bottles) AS total_bottles,
            COUNT(*) AS transaction_count
        FROM sales
        WHERE year(date) = ?
        GROUP BY MONTHNAME(date), MONTH(date)
        ORDER BY month_num;
        """,
        [year],
    ).fetchall()

    return [
        {
            "month": r[0],
            "total_revenue": r[2],
            "total_bottles": r[3],
            "transaction_count": r[4],
        }
        for r in rows
    ]


def query_quality_breakdown(
    conn: duckdb.DuckDBPyConnection, year: int
) -> dict:
    """Return quality issue breakdown (Q5)."""
    row = conn.execute(
        """
        SELECT
            COUNT(*) FILTER (WHERE sale_dollars IS NULL) AS null_sale_dollars,
            COUNT(*) FILTER (WHERE sale_dollars = 0) AS zero_sale_dollars,
            COUNT(*) FILTER (WHERE sale_dollars < 0) AS negative_sale_dollars
        FROM sales
        WHERE year(date) = ?;
        """,
        [year],
    ).fetchone()

    return {
        "null_sale_dollars": row[0],
        "zero_sale_dollars": row[1],
        "negative_sale_dollars": row[2],
        "total_flagged": row[0] + row[1] + row[2],
    }


def generate_insights(conn: duckdb.DuckDBPyConnection, year: int) -> dict:
    """Assemble the full InsightsReport dict for a year."""
    summary = query_summary(conn, year)
    top_sellers = query_top_sellers(conn, year, summary["total_revenue"])
    top_counties = query_top_counties(conn, year)
    monthly_trend = query_monthly_trend(conn, year)
    quality_summary = query_quality_breakdown(conn, year)

    return {
        "year": year,
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "summary": summary,
        "top_sellers": top_sellers,
        "top_counties": top_counties,
        "monthly_trend": monthly_trend,
        "quality_summary": quality_summary,
    }
