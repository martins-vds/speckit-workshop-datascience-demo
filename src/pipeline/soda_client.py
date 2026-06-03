"""SODA API client with year-scoped pagination and retry logic."""

from __future__ import annotations

import time

import math

import httpx

from pipeline.config import PAGE_SIZE, SODA_APP_TOKEN, SODA_BASE_URL

MAX_RETRIES = 3
BACKOFF_BASE = 2  # seconds


class RateLimitExceeded(Exception):
    """Raised when SODA API returns HTTP 429 after all retries."""


class ConnectionFailed(Exception):
    """Raised on network/connection errors."""


class MalformedResponse(Exception):
    """Raised when SODA API response cannot be parsed as JSON list."""


def fetch_year(year: int) -> list[dict]:
    """Fetch all records for a given year from the SODA API.

    Pages through the API using $limit/$offset with year-scoped $where.
    Prints page-by-page progress to stdout.
    """
    headers: dict[str, str] = {}
    if SODA_APP_TOKEN:
        headers["X-App-Token"] = SODA_APP_TOKEN

    where_clause = (
        f"date between '{year}-01-01T00:00:00' and '{year}-12-31T23:59:59'"
    )
    offset = 0
    all_rows: list[dict] = []
    page = 0
    prev_first_row: dict | None = None

    print(f"Fetching Iowa Liquor Sales for {year}...")

    with httpx.Client(timeout=30.0) as client:
        total_count = _fetch_count(client, headers, where_clause)
        if total_count is not None:
            total_pages = math.ceil(total_count / PAGE_SIZE)
            print(f"  Total records for {year}: {total_count:,} ({total_pages} pages)")
        else:
            total_pages = None

        while True:
            params = {
                "$where": where_clause,
                "$limit": str(PAGE_SIZE),
                "$offset": str(offset),
                "$order": "invoice_line_no",
            }
            rows = _request_with_retry(client, headers, params)
            page += 1

            if len(rows) == 0:
                break

            # Detect duplicate pages (API silently ignoring $offset)
            if prev_first_row is not None and rows[0] == prev_first_row:
                print(
                    f"  Warning: Page {page} returned duplicate data "
                    f"(API may not support $offset > {offset - PAGE_SIZE}). "
                    f"Stopping pagination.",
                    file=__import__("sys").stderr,
                )
                break
            prev_first_row = rows[0]

            page_label = f"Page {page}/{total_pages}" if total_pages else f"Page {page}"
            print(f"  {page_label}: {len(rows)} records (total so far: {len(all_rows) + len(rows):,})")
            all_rows.extend(rows)

            if len(rows) < PAGE_SIZE:
                break

            offset += PAGE_SIZE

    return all_rows


def _fetch_count(
    client: httpx.Client,
    headers: dict[str, str],
    where_clause: str,
) -> int | None:
    """Query the total record count for the given $where filter.

    Returns None if the count query fails (pagination still proceeds).
    """
    params = {
        "$select": "count(*)",
        "$where": where_clause,
    }
    try:
        rows = _request_with_retry(client, headers, params)
        if rows and isinstance(rows[0], dict):
            # The API returns [{"count": "123456"}] or [{"count_1": "123456"}]
            value = next(iter(rows[0].values()))
            return int(value)
    except Exception:
        pass
    return None


def _request_with_retry(
    client: httpx.Client,
    headers: dict[str, str],
    params: dict[str, str],
) -> list[dict]:
    """Make a single API request with retry on HTTP 429 and connection errors."""
    last_exc: Exception | None = None
    for attempt in range(MAX_RETRIES + 1):
        try:
            response = client.get(
                SODA_BASE_URL, headers=headers, params=params
            )
        except (httpx.ConnectError, httpx.TimeoutException, httpx.RemoteProtocolError) as exc:
            last_exc = exc
            if attempt < MAX_RETRIES:
                wait = BACKOFF_BASE * (2**attempt)
                time.sleep(wait)
                continue
            raise ConnectionFailed(str(exc)) from exc

        if response.status_code == 429:
            if attempt < MAX_RETRIES:
                wait = BACKOFF_BASE * (2**attempt)
                time.sleep(wait)
                continue
            raise RateLimitExceeded(
                "SODA API rate limit exceeded after retries."
            )

        if response.status_code >= 500:
            raise ConnectionFailed(
                f"Server error: HTTP {response.status_code}"
            )

        response.raise_for_status()

        try:
            data = response.json()
        except Exception as exc:
            raise MalformedResponse(
                "Response could not be parsed as JSON."
            ) from exc

        if not isinstance(data, list):
            raise MalformedResponse("Expected a JSON array from SODA API.")

        return data

    raise RateLimitExceeded("SODA API rate limit exceeded after retries.")
