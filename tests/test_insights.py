"""Unit tests for insights query functions."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import duckdb
import pytest

from pipeline.db import ensure_schema, upsert_year
from pipeline.transform import transform
from pipeline.insights import (
    generate_insights,
    query_monthly_trend,
    query_quality_breakdown,
    query_summary,
    query_top_counties,
    query_top_sellers,
)

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "soda_2020_10rows.json"


@pytest.fixture
def fixture_rows() -> list[dict]:
    return json.loads(FIXTURE_PATH.read_text())


@pytest.fixture
def populated_db(fixture_rows):
    """In-memory DuckDB with the 10-row fixture ingested."""
    conn = duckdb.connect(":memory:")
    ensure_schema(conn)
    df, _ = transform(fixture_rows)
    upsert_year(conn, 2020, df)
    yield conn
    conn.close()


class TestQuerySummary:
    def test_total_rows(self, populated_db):
        result = query_summary(populated_db, 2020)
        assert result["total_rows"] == 10

    def test_total_revenue(self, populated_db):
        result = query_summary(populated_db, 2020)
        assert abs(result["total_revenue"] - 1221.07) < 0.01

    def test_quality_flagged_rows(self, populated_db):
        result = query_summary(populated_db, 2020)
        assert result["quality_flagged_rows"] == 2

    def test_date_range(self, populated_db):
        result = query_summary(populated_db, 2020)
        assert result["date_range"]["start"] == "2020-01-08"
        assert result["date_range"]["end"] == "2020-12-24"

    def test_empty_year_returns_zero_rows(self, populated_db):
        result = query_summary(populated_db, 2019)
        assert result["total_rows"] == 0


class TestQueryTopSellers:
    def test_returns_items(self, populated_db):
        sellers = query_top_sellers(populated_db, 2020, 1221.07)
        assert len(sellers) > 0
        assert len(sellers) <= 10

    def test_first_item_is_highest_revenue(self, populated_db):
        sellers = query_top_sellers(populated_db, 2020, 1221.07)
        assert sellers[0]["item_description"] == "CROWN ROYAL"
        assert abs(sellers[0]["total_revenue"] - 459.12) < 0.01

    def test_pct_of_total(self, populated_db):
        sellers = query_top_sellers(populated_db, 2020, 1221.07)
        assert abs(sellers[0]["pct_of_total"] - 37.60) < 0.1

    def test_each_seller_has_required_keys(self, populated_db):
        sellers = query_top_sellers(populated_db, 2020, 1221.07)
        for s in sellers:
            assert "item_description" in s
            assert "total_revenue" in s
            assert "bottles_sold" in s
            assert "pct_of_total" in s


class TestQueryTopCounties:
    def test_returns_counties(self, populated_db):
        counties = query_top_counties(populated_db, 2020)
        assert len(counties) == 7

    def test_ordered_by_revenue(self, populated_db):
        counties = query_top_counties(populated_db, 2020)
        revenues = [c["total_revenue"] for c in counties]
        assert revenues == sorted(revenues, reverse=True)

    def test_each_county_has_required_keys(self, populated_db):
        counties = query_top_counties(populated_db, 2020)
        for c in counties:
            assert "county" in c
            assert "total_revenue" in c
            assert "store_count" in c


class TestQueryMonthlyTrend:
    def test_returns_10_months(self, populated_db):
        trend = query_monthly_trend(populated_db, 2020)
        assert len(trend) == 10

    def test_ordered_chronologically(self, populated_db):
        trend = query_monthly_trend(populated_db, 2020)
        month_order = [
            "January",
            "February",
            "March",
            "April",
            "May",
            "June",
            "July",
            "August",
            "September",
            "October",
            "November",
            "December",
        ]
        months = [entry["month"] for entry in trend]
        expected = [m for m in month_order if m in months]
        assert months == expected

    def test_each_entry_has_required_keys(self, populated_db):
        trend = query_monthly_trend(populated_db, 2020)
        for entry in trend:
            assert "month" in entry
            assert "total_revenue" in entry
            assert "total_bottles" in entry
            assert "transaction_count" in entry


class TestQueryQualityBreakdown:
    def test_null_count(self, populated_db):
        result = query_quality_breakdown(populated_db, 2020)
        assert result["null_sale_dollars"] == 1

    def test_zero_count(self, populated_db):
        result = query_quality_breakdown(populated_db, 2020)
        assert result["zero_sale_dollars"] == 0

    def test_negative_count(self, populated_db):
        result = query_quality_breakdown(populated_db, 2020)
        assert result["negative_sale_dollars"] == 1

    def test_total_flagged(self, populated_db):
        result = query_quality_breakdown(populated_db, 2020)
        assert result["total_flagged"] == 2


class TestGenerateInsights:
    def test_has_all_top_level_keys(self, populated_db):
        with patch("pipeline.insights.datetime") as mock_dt:
            mock_dt.datetime.now.return_value.isoformat.return_value = (
                "2026-06-03T12:00:00"
            )
            report = generate_insights(populated_db, 2020)

        assert "year" in report
        assert "generated_at" in report
        assert "summary" in report
        assert "top_sellers" in report
        assert "top_counties" in report
        assert "monthly_trend" in report
        assert "quality_summary" in report

    def test_year_field(self, populated_db):
        report = generate_insights(populated_db, 2020)
        assert report["year"] == 2020
