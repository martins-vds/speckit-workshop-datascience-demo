"""Unit tests for DuckDB operations (db.py)."""

from __future__ import annotations

import duckdb
import pytest

from pipeline.db import ensure_schema, get_connection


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
            "invoice_line_no", "date", "store", "name", "address",
            "city", "zipcode", "county_number", "county", "category",
            "category_name", "vendor_no", "vendor_name", "itemno",
            "im_desc", "pack", "bottle_volume_ml", "state_bottle_cost",
            "state_bottle_retail", "sale_bottles", "sale_dollars",
            "sale_liters", "sale_gallons", "_quality_flag",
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
