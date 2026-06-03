"""Unit tests for Polars transform pipeline (transform.py)."""

from __future__ import annotations

import polars as pl

from pipeline.transform import transform


def _make_row(**overrides) -> dict:
    """Build a minimal valid SODA row with optional overrides."""
    base = {
        "invoice_line_no": "INV-00000000001",
        "date": "2020-06-15T00:00:00.000",
        "store": "4777",
        "name": "TEST STORE",
        "address": "123 MAIN ST",
        "city": "DES MOINES",
        "zipcode": "50309",
        "county_number": "77",
        "county": "POLK",
        "category": "1081600",
        "category_name": "WHISKEY LIQUEUR",
        "vendor_no": "421",
        "vendor_name": "TEST VENDOR",
        "itemno": "65013",
        "im_desc": "TEST ITEM",
        "pack": "12",
        "bottle_volume_ml": "750",
        "state_bottle_cost": "10.50",
        "state_bottle_retail": "15.75",
        "sale_bottles": "6",
        "sale_dollars": "94.50",
        "sale_liters": "4.50",
        "sale_gallons": "1.19",
    }
    base.update(overrides)
    return base


class TestTypeCasting:
    """Verify all numeric and date columns are cast to correct Polars types."""

    def test_date_cast_to_datetime(self):
        df, _ = transform([_make_row()])
        assert df.schema["date"] == pl.Datetime

    def test_int_columns_cast_to_int32(self):
        df, _ = transform([_make_row()])
        for col in ("pack", "bottle_volume_ml", "sale_bottles"):
            assert df.schema[col] == pl.Int32, f"{col} should be Int32"

    def test_float_columns_cast_to_float64(self):
        df, _ = transform([_make_row()])
        for col in (
            "state_bottle_cost",
            "state_bottle_retail",
            "sale_dollars",
            "sale_liters",
            "sale_gallons",
        ):
            assert df.schema[col] == pl.Float64, f"{col} should be Float64"

    def test_string_columns_remain_utf8(self):
        df, _ = transform([_make_row()])
        for col in ("invoice_line_no", "store", "name", "city", "zipcode"):
            assert df.schema[col] == pl.String, f"{col} should be String/Utf8"


class TestQualityFlag:
    """Verify _quality_flag logic."""

    def test_quality_flag_true_when_sale_dollars_null(self):
        row = _make_row(sale_dollars=None)
        df, quality_count = transform([row])
        assert df["_quality_flag"][0] is True
        assert quality_count == 1

    def test_quality_flag_true_when_sale_dollars_zero(self):
        row = _make_row(sale_dollars="0")
        df, quality_count = transform([row])
        assert df["_quality_flag"][0] is True
        assert quality_count == 1

    def test_quality_flag_true_when_sale_dollars_negative(self):
        row = _make_row(sale_dollars="-3.50")
        df, quality_count = transform([row])
        assert df["_quality_flag"][0] is True
        assert quality_count == 1

    def test_quality_flag_false_for_valid_row(self):
        row = _make_row(sale_dollars="94.50")
        df, quality_count = transform([row])
        assert df["_quality_flag"][0] is False
        assert quality_count == 0

    def test_quality_count_matches_flagged_rows(self):
        rows = [
            _make_row(invoice_line_no="INV-1", sale_dollars="10.00"),
            _make_row(invoice_line_no="INV-2", sale_dollars=None),
            _make_row(invoice_line_no="INV-3", sale_dollars="-5.00"),
            _make_row(invoice_line_no="INV-4", sale_dollars="20.00"),
        ]
        df, quality_count = transform(rows)
        assert quality_count == 2
        assert df.filter(pl.col("_quality_flag")).height == 2


class TestColumnDropping:
    """Verify unwanted columns are dropped."""

    def test_store_location_dropped(self):
        row = _make_row()
        row["store_location"] = {"type": "Point", "coordinates": [-93.6, 41.6]}
        df, _ = transform([row])
        assert "store_location" not in df.columns

    def test_computed_region_columns_dropped(self):
        row = _make_row()
        row[":@computed_region_test_1"] = "12345"
        row[":@computed_region_test_2"] = "67890"
        df, _ = transform([row])
        assert not any(c.startswith(":@computed_region_") for c in df.columns)

    def test_standard_columns_preserved(self):
        row = _make_row()
        row["store_location"] = {"type": "Point", "coordinates": [-93.6, 41.6]}
        row[":@computed_region_foo"] = "bar"
        df, _ = transform([row])
        expected = {
            "invoice_line_no",
            "date",
            "store",
            "name",
            "address",
            "city",
            "zipcode",
            "county_number",
            "county",
            "category",
            "category_name",
            "vendor_no",
            "vendor_name",
            "itemno",
            "im_desc",
            "pack",
            "bottle_volume_ml",
            "state_bottle_cost",
            "state_bottle_retail",
            "sale_bottles",
            "sale_dollars",
            "sale_liters",
            "sale_gallons",
            "_quality_flag",
        }
        assert set(df.columns) == expected


class TestRowPreservation:
    """Verify no rows are dropped — quality rows are flagged, not removed."""

    def test_row_count_preserved(self):
        rows = [
            _make_row(invoice_line_no="INV-1", sale_dollars="10.00"),
            _make_row(invoice_line_no="INV-2", sale_dollars=None),
            _make_row(invoice_line_no="INV-3", sale_dollars="-1.00"),
        ]
        df, _ = transform(rows)
        assert df.height == 3
