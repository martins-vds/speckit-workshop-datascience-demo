"""Golden-file integration test: full pipeline with 10-row fixture."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import duckdb
import pytest

from pipeline.soda_client import fetch_year
from pipeline.transform import transform
from pipeline.db import ensure_schema, upsert_year, get_connection

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "soda_2020_10rows.json"


@pytest.fixture
def fixture_rows() -> list[dict]:
    """Load the golden-file fixture."""
    return json.loads(FIXTURE_PATH.read_text())


@pytest.fixture
def in_memory_db():
    """Create an in-memory DuckDB connection with schema."""
    conn = duckdb.connect(":memory:")
    ensure_schema(conn)
    yield conn
    conn.close()


def _mock_httpx_single_page(fixture_rows):
    """Return a mock httpx response that serves fixture_rows in one page."""
    resp = MagicMock()
    resp.status_code = 200
    resp.json.return_value = fixture_rows
    resp.raise_for_status = MagicMock()
    return resp


class TestGoldenFileIntegration:
    """End-to-end: mock API → transform → DuckDB → verify."""

    @patch("pipeline.soda_client.httpx.Client")
    def test_full_pipeline(self, mock_client_cls, fixture_rows, in_memory_db):
        """Run the full ingest pipeline against the 10-row fixture."""
        # Arrange: mock httpx to return the fixture data
        client = MagicMock()
        mock_client_cls.return_value.__enter__ = MagicMock(return_value=client)
        mock_client_cls.return_value.__exit__ = MagicMock(return_value=False)
        client.get.return_value = _mock_httpx_single_page(fixture_rows)

        # Act: fetch → transform → upsert
        rows = fetch_year(2020)
        df, quality_count = transform(rows)
        upsert_year(in_memory_db, 2020, df)

        # Assert: correct record counts
        assert len(rows) == 10, f"Expected 10 fetched rows, got {len(rows)}"
        assert df.height == 10, f"Expected 10 transformed rows, got {df.height}"

        # Assert: DB contains exactly 10 rows
        db_count = in_memory_db.execute("SELECT count(*) FROM sales").fetchone()[0]
        assert db_count == 10, f"Expected 10 DB rows, got {db_count}"

        # Assert: quality flag set correctly
        # Row 3 has sale_dollars=null, row 4 has sale_dollars=-3.50
        assert quality_count == 2, f"Expected 2 quality issues, got {quality_count}"

        flagged = in_memory_db.execute(
            "SELECT count(*) FROM sales WHERE _quality_flag = true"
        ).fetchone()[0]
        assert flagged == 2, f"Expected 2 flagged rows in DB, got {flagged}"

    @patch("pipeline.soda_client.httpx.Client")
    def test_unwanted_columns_dropped(self, mock_client_cls, fixture_rows, in_memory_db):
        """store_location and computed_region columns must not reach DuckDB."""
        client = MagicMock()
        mock_client_cls.return_value.__enter__ = MagicMock(return_value=client)
        mock_client_cls.return_value.__exit__ = MagicMock(return_value=False)
        client.get.return_value = _mock_httpx_single_page(fixture_rows)

        rows = fetch_year(2020)
        df, _ = transform(rows)

        col_names = df.columns
        assert "store_location" not in col_names
        assert not any(c.startswith(":@computed_region_") for c in col_names)

    @patch("pipeline.soda_client.httpx.Client")
    def test_quality_flag_values(self, mock_client_cls, fixture_rows, in_memory_db):
        """Verify specific invoice rows have correct quality flag."""
        client = MagicMock()
        mock_client_cls.return_value.__enter__ = MagicMock(return_value=client)
        mock_client_cls.return_value.__exit__ = MagicMock(return_value=False)
        client.get.return_value = _mock_httpx_single_page(fixture_rows)

        rows = fetch_year(2020)
        df, _ = transform(rows)
        upsert_year(in_memory_db, 2020, df)

        # INV-42111200003 has null sale_dollars → flagged
        flag_null = in_memory_db.execute(
            "SELECT _quality_flag FROM sales WHERE invoice_line_no = 'INV-42111200003'"
        ).fetchone()[0]
        assert flag_null is True

        # INV-42111200004 has negative sale_dollars → flagged
        flag_neg = in_memory_db.execute(
            "SELECT _quality_flag FROM sales WHERE invoice_line_no = 'INV-42111200004'"
        ).fetchone()[0]
        assert flag_neg is True

        # INV-42111200001 has valid sale_dollars → not flagged
        flag_ok = in_memory_db.execute(
            "SELECT _quality_flag FROM sales WHERE invoice_line_no = 'INV-42111200001'"
        ).fetchone()[0]
        assert flag_ok is False
