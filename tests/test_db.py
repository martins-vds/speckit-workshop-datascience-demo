"""Unit tests for DuckDB operations (db.py)."""

from __future__ import annotations

import duckdb
import polars as pl
import pytest

from pipeline.db import ensure_schema, upsert_year


class TestEnsureSchema:
    def test_creates_table_on_fresh_db(self):
        """ensure_schema() creates the sales table in a fresh database."""
        conn = duckdb.connect(":memory:")
        ensure_schema(conn)

        tables = conn.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_name = 'sales'"
        ).fetchall()
        assert len(tables) == 1
        conn.close()

    def test_idempotent_on_existing_table(self):
        """ensure_schema() can be called twice without error."""
        conn = duckdb.connect(":memory:")
        ensure_schema(conn)
        ensure_schema(conn)  # should not raise

        tables = conn.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_name = 'sales'"
        ).fetchall()
        assert len(tables) == 1
        conn.close()

    def test_schema_has_expected_columns(self):
        """The sales table must have all columns from data-model.md."""
        conn = duckdb.connect(":memory:")
        ensure_schema(conn)

        cols = conn.execute(
            "SELECT column_name FROM information_schema.columns "
            "WHERE table_name = 'sales' ORDER BY ordinal_position"
        ).fetchall()
        col_names = [c[0] for c in cols]

        expected = [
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
        ]
        assert col_names == expected
        conn.close()

    def test_invoice_line_no_is_unique(self):
        """UNIQUE constraint on invoice_line_no must exist."""
        conn = duckdb.connect(":memory:")
        ensure_schema(conn)

        # Insert a row, then try to insert a duplicate
        conn.execute(
            "INSERT INTO sales (invoice_line_no, date, _quality_flag) "
            "VALUES ('INV-1', '2020-01-01', false)"
        )
        with pytest.raises(duckdb.ConstraintException):
            conn.execute(
                "INSERT INTO sales (invoice_line_no, date, _quality_flag) "
                "VALUES ('INV-1', '2020-01-01', false)"
            )
        conn.close()


def _make_df(rows: list[dict]) -> pl.DataFrame:
    """Build a Polars DataFrame matching the sales schema from raw dicts."""
    from pipeline.transform import transform

    return transform(rows)[0]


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


class TestUpsertYear:
    def test_inserts_rows_correctly(self):
        """upsert_year() inserts rows into the sales table."""
        conn = duckdb.connect(":memory:")
        ensure_schema(conn)

        rows = [
            _make_row(invoice_line_no="INV-1"),
            _make_row(invoice_line_no="INV-2"),
        ]
        df = _make_df(rows)
        upsert_year(conn, 2020, df)

        count = conn.execute("SELECT count(*) FROM sales").fetchone()[0]
        assert count == 2
        conn.close()

    def test_idempotent_upsert_replaces_old_rows(self):
        """upsert_year() deletes old rows for the same year before inserting."""
        conn = duckdb.connect(":memory:")
        ensure_schema(conn)

        rows = [_make_row(invoice_line_no="INV-1")]
        df = _make_df(rows)
        upsert_year(conn, 2020, df)

        # Upsert again with different data for the same year
        rows2 = [
            _make_row(invoice_line_no="INV-A"),
            _make_row(invoice_line_no="INV-B"),
        ]
        df2 = _make_df(rows2)
        upsert_year(conn, 2020, df2)

        count = conn.execute("SELECT count(*) FROM sales").fetchone()[0]
        assert count == 2  # old row replaced, not 3 total

        # Verify old row is gone
        old = conn.execute(
            "SELECT count(*) FROM sales WHERE invoice_line_no = 'INV-1'"
        ).fetchone()[0]
        assert old == 0
        conn.close()

    def test_transaction_rolls_back_on_error(self):
        """If an error occurs during upsert, the transaction rolls back."""
        conn = duckdb.connect(":memory:")
        ensure_schema(conn)

        # Insert initial data
        rows = [_make_row(invoice_line_no="INV-1")]
        df = _make_df(rows)
        upsert_year(conn, 2020, df)

        # Create a bad DataFrame that will cause an insert error
        # (wrong number of columns)
        bad_df = pl.DataFrame({"bad_col": [1, 2, 3]})
        with pytest.raises(Exception):
            upsert_year(conn, 2020, bad_df)

        # Original data should still be intact after rollback
        count = conn.execute("SELECT count(*) FROM sales").fetchone()[0]
        assert count == 1
        conn.close()
