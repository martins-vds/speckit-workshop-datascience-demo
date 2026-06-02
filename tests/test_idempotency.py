"""Idempotency test: running ingest twice yields the same result."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock, patch

import duckdb
import pytest

from pipeline.db import ensure_schema, upsert_year
from pipeline.soda_client import fetch_year
from pipeline.transform import transform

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


class TestIdempotency:
    """Running the pipeline twice with the same data must not duplicate rows."""

    @patch("pipeline.soda_client.httpx.Client")
    def test_row_count_unchanged_after_second_run(
        self, mock_client_cls, fixture_rows, in_memory_db
    ):
        """Ingest the same year twice → row count stays at 10."""
        client = MagicMock()
        mock_client_cls.return_value.__enter__ = MagicMock(return_value=client)
        mock_client_cls.return_value.__exit__ = MagicMock(return_value=False)
        client.get.return_value = _mock_httpx_single_page(fixture_rows)

        # First run
        rows = fetch_year(2020)
        df, _ = transform(rows)
        upsert_year(in_memory_db, 2020, df)

        count_after_first = in_memory_db.execute(
            "SELECT count(*) FROM sales"
        ).fetchone()[0]
        assert count_after_first == 10

        # Reset mock for second run
        client.get.return_value = _mock_httpx_single_page(fixture_rows)

        # Second run — same year, same data
        rows2 = fetch_year(2020)
        df2, _ = transform(rows2)
        upsert_year(in_memory_db, 2020, df2)

        count_after_second = in_memory_db.execute(
            "SELECT count(*) FROM sales"
        ).fetchone()[0]
        assert count_after_second == 10, (
            f"Expected 10 rows after second ingest, got {count_after_second}"
        )

    @patch("pipeline.soda_client.httpx.Client")
    def test_quality_flags_unchanged_after_second_run(
        self, mock_client_cls, fixture_rows, in_memory_db
    ):
        """Quality flag counts must be identical after re-ingest."""
        client = MagicMock()
        mock_client_cls.return_value.__enter__ = MagicMock(return_value=client)
        mock_client_cls.return_value.__exit__ = MagicMock(return_value=False)
        client.get.return_value = _mock_httpx_single_page(fixture_rows)

        # First run
        rows = fetch_year(2020)
        df, q1 = transform(rows)
        upsert_year(in_memory_db, 2020, df)

        # Second run
        client.get.return_value = _mock_httpx_single_page(fixture_rows)
        rows2 = fetch_year(2020)
        df2, q2 = transform(rows2)
        upsert_year(in_memory_db, 2020, df2)

        flagged = in_memory_db.execute(
            "SELECT count(*) FROM sales WHERE _quality_flag = true"
        ).fetchone()[0]
        assert q1 == q2
        assert flagged == q1
