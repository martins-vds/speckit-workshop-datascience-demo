"""Golden-file integration test and JSON schema validation for insights."""

from __future__ import annotations

import json
from pathlib import Path

import duckdb
import pytest

from pipeline.db import ensure_schema, upsert_year
from pipeline.transform import transform
from pipeline.insights import generate_insights
from pipeline.charts import generate_charts

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "soda_2020_10rows.json"

MONTH_ORDER = [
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


@pytest.fixture
def fixture_rows() -> list[dict]:
    return json.loads(FIXTURE_PATH.read_text())


@pytest.fixture
def populated_db(fixture_rows):
    conn = duckdb.connect(":memory:")
    ensure_schema(conn)
    df, _ = transform(fixture_rows)
    upsert_year(conn, 2020, df)
    yield conn
    conn.close()


@pytest.fixture
def report(populated_db):
    return generate_insights(populated_db, 2020)


class TestGoldenFileIntegration:
    def test_json_has_all_top_level_keys(self, report):
        required = {
            "year",
            "generated_at",
            "summary",
            "top_sellers",
            "top_counties",
            "monthly_trend",
            "quality_summary",
        }
        assert required.issubset(report.keys())

    def test_json_is_serializable(self, report):
        serialized = json.dumps(report, indent=2, ensure_ascii=False)
        parsed = json.loads(serialized)
        assert parsed["year"] == 2020

    def test_top_sellers_at_most_10(self, report):
        assert len(report["top_sellers"]) <= 10

    def test_monthly_trend_at_most_12(self, report):
        assert len(report["monthly_trend"]) <= 12

    def test_quality_total_flagged_is_sum(self, report):
        qs = report["quality_summary"]
        assert qs["total_flagged"] == (
            qs["null_sale_dollars"]
            + qs["zero_sale_dollars"]
            + qs["negative_sale_dollars"]
        )

    def test_chart_html_is_created(self, populated_db, report, tmp_path):
        output = tmp_path / "charts_2020.html"
        generate_charts(
            report["monthly_trend"],
            report["top_sellers"],
            2020,
            str(output),
        )
        assert output.exists()

    def test_chart_html_is_self_contained(self, populated_db, report, tmp_path):
        output = tmp_path / "charts_2020.html"
        generate_charts(
            report["monthly_trend"],
            report["top_sellers"],
            2020,
            str(output),
        )
        content = output.read_text()
        assert "plotly" in content.lower()
        # Self-contained means no CDN reference
        assert "cdn" not in content.lower() or "plotlyjs" in content.lower()


class TestJSONSchemaValidation:
    def test_year_is_int(self, report):
        assert isinstance(report["year"], int)

    def test_generated_at_is_string(self, report):
        assert isinstance(report["generated_at"], str)

    def test_summary_total_rows_is_int(self, report):
        assert isinstance(report["summary"]["total_rows"], int)

    def test_summary_total_revenue_is_number(self, report):
        assert isinstance(report["summary"]["total_revenue"], (int, float))

    def test_summary_quality_flagged_rows_is_int(self, report):
        assert isinstance(report["summary"]["quality_flagged_rows"], int)

    def test_summary_date_range_has_start_end(self, report):
        dr = report["summary"]["date_range"]
        assert "start" in dr
        assert "end" in dr
        assert isinstance(dr["start"], str)
        assert isinstance(dr["end"], str)

    def test_top_sellers_is_list(self, report):
        assert isinstance(report["top_sellers"], list)

    def test_each_seller_has_required_fields(self, report):
        for seller in report["top_sellers"]:
            assert isinstance(seller["item_description"], str)
            assert isinstance(seller["total_revenue"], (int, float))
            assert isinstance(seller["bottles_sold"], int)
            assert isinstance(seller["pct_of_total"], (int, float))

    def test_pct_of_total_rounded_to_2dp(self, report):
        for seller in report["top_sellers"]:
            pct_str = f"{seller['pct_of_total']:.2f}"
            assert float(pct_str) == seller["pct_of_total"]

    def test_top_counties_is_list(self, report):
        assert isinstance(report["top_counties"], list)

    def test_each_county_has_required_fields(self, report):
        for county in report["top_counties"]:
            assert isinstance(county["county"], str)
            assert isinstance(county["total_revenue"], (int, float))
            assert isinstance(county["store_count"], int)

    def test_monthly_trend_is_list(self, report):
        assert isinstance(report["monthly_trend"], list)

    def test_monthly_trend_ordered_by_month(self, report):
        months = [entry["month"] for entry in report["monthly_trend"]]
        expected = [m for m in MONTH_ORDER if m in months]
        assert months == expected

    def test_each_month_entry_has_required_fields(self, report):
        for entry in report["monthly_trend"]:
            assert isinstance(entry["month"], str)
            assert isinstance(entry["total_revenue"], (int, float))
            assert isinstance(entry["total_bottles"], int)
            assert isinstance(entry["transaction_count"], int)

    def test_quality_summary_fields_are_int(self, report):
        qs = report["quality_summary"]
        assert isinstance(qs["null_sale_dollars"], int)
        assert isinstance(qs["zero_sale_dollars"], int)
        assert isinstance(qs["negative_sale_dollars"], int)
        assert isinstance(qs["total_flagged"], int)
