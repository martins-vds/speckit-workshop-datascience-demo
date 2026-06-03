"""Unit tests for the SODA API client (soda_client.py)."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import httpx
import pytest

from pipeline.soda_client import (
    ConnectionFailed,
    MalformedResponse,
    RateLimitExceeded,
    fetch_year,
)


def _mock_response(status_code: int = 200, json_data=None, text: str = ""):
    """Build a fake httpx.Response."""
    resp = MagicMock(spec=httpx.Response)
    resp.status_code = status_code
    resp.json.return_value = json_data if json_data is not None else []
    resp.text = text
    resp.raise_for_status = MagicMock()
    if status_code >= 400:
        resp.raise_for_status.side_effect = httpx.HTTPStatusError(
            "error", request=MagicMock(), response=resp
        )
    return resp


# ── URL builder / query parameter tests ──────────────────────────────────


class TestSodaURLBuilder:
    """Verify the query params sent to the SODA API."""

    @patch("pipeline.soda_client.httpx.Client")
    def test_where_clause_scopes_to_year(self, mock_client_cls):
        """$where param must scope to the requested year."""
        client = MagicMock()
        mock_client_cls.return_value.__enter__ = MagicMock(return_value=client)
        mock_client_cls.return_value.__exit__ = MagicMock(return_value=False)
        client.get.return_value = _mock_response(200, [])

        fetch_year(2020)

        call_kwargs = client.get.call_args
        params = call_kwargs.kwargs.get("params") or call_kwargs[1].get("params")
        assert "$where" in params
        assert "2020-01-01" in params["$where"]
        assert "2020-12-31" in params["$where"]

    @patch("pipeline.soda_client.httpx.Client")
    def test_order_is_invoice_line_no(self, mock_client_cls):
        client = MagicMock()
        mock_client_cls.return_value.__enter__ = MagicMock(return_value=client)
        mock_client_cls.return_value.__exit__ = MagicMock(return_value=False)
        client.get.return_value = _mock_response(200, [])

        fetch_year(2020)

        params = client.get.call_args.kwargs.get("params") or client.get.call_args[
            1
        ].get("params")
        assert params["$order"] == "invoice_line_no"

    @patch("pipeline.soda_client.httpx.Client")
    def test_limit_is_page_size(self, mock_client_cls):
        client = MagicMock()
        mock_client_cls.return_value.__enter__ = MagicMock(return_value=client)
        mock_client_cls.return_value.__exit__ = MagicMock(return_value=False)
        client.get.return_value = _mock_response(200, [])

        fetch_year(2020)

        params = client.get.call_args.kwargs.get("params") or client.get.call_args[
            1
        ].get("params")
        assert params["$limit"] == "50000"


# ── Single-page and multi-page pagination ─────────────────────────────────


class TestFetchYearPagination:
    @patch("pipeline.soda_client.httpx.Client")
    def test_single_page_fetch(self, mock_client_cls):
        """When API returns fewer rows than PAGE_SIZE, fetch completes in one page."""
        client = MagicMock()
        mock_client_cls.return_value.__enter__ = MagicMock(return_value=client)
        mock_client_cls.return_value.__exit__ = MagicMock(return_value=False)

        rows = [{"invoice_line_no": f"INV-{i}"} for i in range(100)]
        client.get.return_value = _mock_response(200, rows)

        result = fetch_year(2020)

        assert len(result) == 100
        assert client.get.call_count == 2  # 1 count query + 1 data page

    @patch("pipeline.soda_client.PAGE_SIZE", 3)
    @patch("pipeline.soda_client.httpx.Client")
    def test_multi_page_pagination(self, mock_client_cls):
        """When first page is full, pagination continues until a partial page."""
        client = MagicMock()
        mock_client_cls.return_value.__enter__ = MagicMock(return_value=client)
        mock_client_cls.return_value.__exit__ = MagicMock(return_value=False)

        page1 = [{"invoice_line_no": f"INV-{i}"} for i in range(3)]
        page2 = [{"invoice_line_no": f"INV-{i}"} for i in range(3, 5)]

        count_resp = _mock_response(200, [{"count": "5"}])
        client.get.side_effect = [
            count_resp,
            _mock_response(200, page1),
            _mock_response(200, page2),
        ]

        result = fetch_year(2020)

        assert len(result) == 5
        assert client.get.call_count == 3  # 1 count query + 2 data pages

    @patch("pipeline.soda_client.PAGE_SIZE", 3)
    @patch("pipeline.soda_client.httpx.Client")
    def test_pagination_terminates_on_duplicate_pages(self, mock_client_cls):
        """When the API ignores $offset and returns the same rows, pagination must stop."""
        client = MagicMock()
        mock_client_cls.return_value.__enter__ = MagicMock(return_value=client)
        mock_client_cls.return_value.__exit__ = MagicMock(return_value=False)

        # Simulate the API ignoring $offset — always returns the same full page
        same_page = [{"invoice_line_no": f"INV-{i}"} for i in range(3)]
        client.get.return_value = _mock_response(200, same_page)

        result = fetch_year(2020)

        # Should detect duplicate data and stop, not loop forever
        assert len(result) == 3  # only first page's data
        assert (
            client.get.call_count == 3
        )  # 1 count query + page 1 + dup detection on page 2

    @patch("pipeline.soda_client.httpx.Client")
    def test_empty_response_returns_empty_list(self, mock_client_cls):
        """When API returns zero rows, result is an empty list."""
        client = MagicMock()
        mock_client_cls.return_value.__enter__ = MagicMock(return_value=client)
        mock_client_cls.return_value.__exit__ = MagicMock(return_value=False)
        client.get.return_value = _mock_response(200, [])

        result = fetch_year(2020)

        assert result == []


# ── Retry logic ───────────────────────────────────────────────────────────


class TestRetryLogic:
    @patch("pipeline.soda_client.time.sleep")
    @patch("pipeline.soda_client.httpx.Client")
    def test_429_retry_succeeds_after_two_failures(self, mock_client_cls, mock_sleep):
        """HTTP 429 twice then success → returns data."""
        client = MagicMock()
        mock_client_cls.return_value.__enter__ = MagicMock(return_value=client)
        mock_client_cls.return_value.__exit__ = MagicMock(return_value=False)

        r429 = _mock_response(429)
        r429.raise_for_status = MagicMock()  # don't raise on 429, handled by retry
        ok = _mock_response(200, [{"invoice_line_no": "INV-1"}])
        count_resp = _mock_response(200, [{"count": "1"}])

        client.get.side_effect = [count_resp, r429, r429, ok]

        result = fetch_year(2020)

        assert len(result) == 1
        assert mock_sleep.call_count == 2

    @patch("pipeline.soda_client.time.sleep")
    @patch("pipeline.soda_client.httpx.Client")
    def test_429_exhaustion_raises(self, mock_client_cls, mock_sleep):
        """HTTP 429 on all attempts → RateLimitExceeded."""
        client = MagicMock()
        mock_client_cls.return_value.__enter__ = MagicMock(return_value=client)
        mock_client_cls.return_value.__exit__ = MagicMock(return_value=False)

        r429 = _mock_response(429)
        r429.raise_for_status = MagicMock()
        client.get.return_value = r429

        with pytest.raises(RateLimitExceeded):
            fetch_year(2020)


# ── Error conditions ─────────────────────────────────────────────────────


class TestErrorConditions:
    @patch("pipeline.soda_client.time.sleep")
    @patch("pipeline.soda_client.httpx.Client")
    def test_connection_error_retries_then_raises(self, mock_client_cls, mock_sleep):
        """ConnectError should be retried MAX_RETRIES times before raising."""
        client = MagicMock()
        mock_client_cls.return_value.__enter__ = MagicMock(return_value=client)
        mock_client_cls.return_value.__exit__ = MagicMock(return_value=False)
        client.get.side_effect = httpx.ConnectError("connection refused")

        with pytest.raises(ConnectionFailed):
            fetch_year(2020)

        # 4 calls for count query (all fail, caught by _fetch_count) + 4 calls for data query
        assert client.get.call_count == 8
        assert mock_sleep.call_count == 6  # 3 retries for count + 3 retries for data

    @patch("pipeline.soda_client.time.sleep")
    @patch("pipeline.soda_client.httpx.Client")
    def test_connection_error_succeeds_after_retry(self, mock_client_cls, mock_sleep):
        """ConnectError twice then success → returns data."""
        client = MagicMock()
        mock_client_cls.return_value.__enter__ = MagicMock(return_value=client)
        mock_client_cls.return_value.__exit__ = MagicMock(return_value=False)

        ok = _mock_response(200, [])
        client.get.side_effect = [
            _mock_response(200, [{"count": "0"}]),
            httpx.ConnectError("connection refused"),
            httpx.ConnectError("connection refused"),
            ok,
        ]

        result = fetch_year(2020)

        assert result == []
        assert client.get.call_count == 4  # 1 count + 2 errors + 1 success
        assert mock_sleep.call_count == 2

    @patch("pipeline.soda_client.httpx.Client")
    def test_malformed_json_raises(self, mock_client_cls):
        client = MagicMock()
        mock_client_cls.return_value.__enter__ = MagicMock(return_value=client)
        mock_client_cls.return_value.__exit__ = MagicMock(return_value=False)

        resp = _mock_response(200)
        resp.json.side_effect = ValueError("not json")
        client.get.return_value = resp

        with pytest.raises(MalformedResponse):
            fetch_year(2020)

    @patch("pipeline.soda_client.httpx.Client")
    def test_non_list_json_raises(self, mock_client_cls):
        """API returning a dict instead of a list → MalformedResponse."""
        client = MagicMock()
        mock_client_cls.return_value.__enter__ = MagicMock(return_value=client)
        mock_client_cls.return_value.__exit__ = MagicMock(return_value=False)

        resp = _mock_response(200, {"error": "oops"})
        client.get.return_value = resp

        with pytest.raises(MalformedResponse):
            fetch_year(2020)
