"""Unit tests for Plotly chart generation."""

from __future__ import annotations


import pytest

from pipeline.charts import generate_charts


@pytest.fixture
def sample_monthly_trend():
    return [
        {
            "month": "January",
            "total_revenue": 100.0,
            "total_bottles": 6,
            "transaction_count": 1,
        },
        {
            "month": "March",
            "total_revenue": 77.40,
            "total_bottles": 12,
            "transaction_count": 1,
        },
        {
            "month": "June",
            "total_revenue": 459.12,
            "total_bottles": 24,
            "transaction_count": 1,
        },
    ]


@pytest.fixture
def sample_top_sellers():
    return [
        {
            "item_description": "CROWN ROYAL",
            "total_revenue": 459.12,
            "bottles_sold": 24,
            "pct_of_total": 37.60,
        },
        {
            "item_description": "FIREBALL CINNAMON WHISKEY",
            "total_revenue": 77.40,
            "bottles_sold": 12,
            "pct_of_total": 6.34,
        },
    ]


class TestGenerateCharts:
    def test_creates_html_file(
        self, tmp_path, sample_monthly_trend, sample_top_sellers
    ):
        output = tmp_path / "charts_2020.html"
        generate_charts(sample_monthly_trend, sample_top_sellers, 2020, str(output))
        assert output.exists()

    def test_file_is_nonempty(self, tmp_path, sample_monthly_trend, sample_top_sellers):
        output = tmp_path / "charts_2020.html"
        generate_charts(sample_monthly_trend, sample_top_sellers, 2020, str(output))
        assert output.stat().st_size > 0

    def test_contains_plotlyjs(
        self, tmp_path, sample_monthly_trend, sample_top_sellers
    ):
        output = tmp_path / "charts_2020.html"
        generate_charts(sample_monthly_trend, sample_top_sellers, 2020, str(output))
        content = output.read_text()
        assert "plotly" in content.lower()

    def test_contains_monthly_revenue_title(
        self, tmp_path, sample_monthly_trend, sample_top_sellers
    ):
        output = tmp_path / "charts_2020.html"
        generate_charts(sample_monthly_trend, sample_top_sellers, 2020, str(output))
        content = output.read_text()
        assert "Monthly Revenue" in content

    def test_contains_top_items_title(
        self, tmp_path, sample_monthly_trend, sample_top_sellers
    ):
        output = tmp_path / "charts_2020.html"
        generate_charts(sample_monthly_trend, sample_top_sellers, 2020, str(output))
        content = output.read_text()
        assert "Top 10 Items" in content

    def test_empty_data_does_not_crash(self, tmp_path):
        output = tmp_path / "charts_empty.html"
        generate_charts([], [], 2020, str(output))
        assert output.exists()
        assert output.stat().st_size > 0
