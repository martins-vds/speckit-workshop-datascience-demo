"""CLI error handling tests per error-codes contract."""

from __future__ import annotations

import pytest

from pipeline.cli import main


class TestInvalidYear:
    def test_non_numeric_year_exits_2(self, capsys):
        """pipeline ingest --year abc → exit 2."""
        with pytest.raises(SystemExit) as exc_info:
            main(["ingest", "--year", "abc"])

        assert exc_info.value.code == 2
        captured = capsys.readouterr()
        assert "Invalid year 'abc'" in captured.err
        assert "4-digit year" in captured.err

    def test_short_year_exits_2(self, capsys):
        """pipeline ingest --year 20 → exit 2."""
        with pytest.raises(SystemExit) as exc_info:
            main(["ingest", "--year", "20"])

        assert exc_info.value.code == 2
        captured = capsys.readouterr()
        assert "Invalid year '20'" in captured.err

    def test_long_year_exits_2(self, capsys):
        """pipeline ingest --year 12345 → exit 2."""
        with pytest.raises(SystemExit) as exc_info:
            main(["ingest", "--year", "12345"])

        assert exc_info.value.code == 2
        captured = capsys.readouterr()
        assert "Invalid year '12345'" in captured.err


class TestFutureYear:
    def test_future_year_exits_2(self, capsys):
        """pipeline ingest --year 2030 → exit 2."""
        with pytest.raises(SystemExit) as exc_info:
            main(["ingest", "--year", "2030"])

        assert exc_info.value.code == 2
        captured = capsys.readouterr()
        assert "2030 is in the future" in captured.err


class TestNoRecords:
    def test_no_records_exits_1(self, capsys, monkeypatch):
        """Empty API response → exit 1, message to stderr."""
        from unittest.mock import patch

        with patch("pipeline.soda_client.fetch_year", return_value=[]) as mock_fetch:
            monkeypatch.setattr("pipeline.cli.fetch_year", mock_fetch, raising=False)
            # We need to patch where it's looked up inside _run_ingest
            with patch("pipeline.soda_client.httpx.Client") as mock_client_cls:
                from unittest.mock import MagicMock

                client = MagicMock()
                mock_client_cls.return_value.__enter__ = MagicMock(return_value=client)
                mock_client_cls.return_value.__exit__ = MagicMock(return_value=False)
                resp = MagicMock()
                resp.status_code = 200
                resp.json.return_value = []
                resp.raise_for_status = MagicMock()
                client.get.return_value = resp

                with pytest.raises(SystemExit) as exc_info:
                    main(["ingest", "--year", "2020"])

        assert exc_info.value.code == 1
        captured = capsys.readouterr()
        assert "No records found for 2020" in captured.err
