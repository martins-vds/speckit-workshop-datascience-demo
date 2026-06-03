"""Error handling tests for the insights CLI command."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch, MagicMock

import duckdb
import pytest

from pipeline.cli import main
from pipeline.db import ensure_schema, upsert_year
from pipeline.transform import transform

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "soda_2020_10rows.json"


class TestNoDataForYear:
    def test_exits_with_code_1(self, tmp_path):
        db_path = str(tmp_path / "empty.duckdb")
        conn = duckdb.connect(db_path)
        ensure_schema(conn)
        conn.close()

        with patch("pipeline.config.DUCKDB_PATH", db_path):
            with pytest.raises(SystemExit) as exc_info:
                main(["insights", "--year", "2019"])
        assert exc_info.value.code == 1

    def test_prints_correct_error_message(self, tmp_path, capsys):
        db_path = str(tmp_path / "empty.duckdb")
        conn = duckdb.connect(db_path)
        ensure_schema(conn)
        conn.close()

        with patch("pipeline.config.DUCKDB_PATH", db_path):
            with pytest.raises(SystemExit):
                main(["insights", "--year", "2019"])

        captured = capsys.readouterr()
        assert "Error: no data for 2019" in captured.err
        assert "pipeline ingest --year 2019" in captured.err


class TestInvalidYearInsights:
    def test_non_numeric_year_exits_2(self, capsys):
        with pytest.raises(SystemExit) as exc_info:
            main(["insights", "--year", "abc"])
        assert exc_info.value.code == 2
        captured = capsys.readouterr()
        assert "Invalid year" in captured.err

    def test_future_year_exits_2(self, capsys):
        with pytest.raises(SystemExit) as exc_info:
            main(["insights", "--year", "9999"])
        assert exc_info.value.code == 2
        captured = capsys.readouterr()
        assert "in the future" in captured.err


class TestDuckDBReadError:
    def test_db_connection_error_exits_6(self, capsys):
        with patch(
            "pipeline.db.get_connection",
            side_effect=Exception("connection failed"),
        ):
            with pytest.raises(SystemExit) as exc_info:
                main(["insights", "--year", "2020"])
        assert exc_info.value.code == 6
        captured = capsys.readouterr()
        assert "Failed to read from database" in captured.err

    def test_db_query_error_exits_6(self, tmp_path, capsys):
        mock_conn = MagicMock()
        mock_conn.execute.side_effect = Exception("query failed")
        with patch("pipeline.db.get_connection", return_value=mock_conn):
            with pytest.raises(SystemExit) as exc_info:
                main(["insights", "--year", "2020"])
        assert exc_info.value.code == 6


class TestFileWriteError:
    def test_write_error_exits_7(self, tmp_path, capsys):
        # Create a DB with data
        db_path = str(tmp_path / "test.duckdb")
        conn = duckdb.connect(db_path)
        ensure_schema(conn)
        rows = json.loads(FIXTURE_PATH.read_text())
        df, _ = transform(rows)
        upsert_year(conn, 2020, df)
        conn.close()

        with (
            patch("pipeline.config.DUCKDB_PATH", db_path),
            patch("os.makedirs", side_effect=OSError("permission denied")),
        ):
            with pytest.raises(SystemExit) as exc_info:
                main(["insights", "--year", "2020"])
        assert exc_info.value.code == 7
        captured = capsys.readouterr()
        assert "Failed to write output files" in captured.err
