# Contract: Error Codes & Failure Modes

**Feature**: `001-liquor-sales-ingest` | **Date**: 2026-06-02

## Exit Code Table

| Exit Code | Condition                                    | stderr Message                                                                                 |
| --------- | -------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| 0         | Success                                      | *(none — summary printed to stdout)*                                                           |
| 1         | No records found for valid year              | `No records found for <YEAR>.`                                                                 |
| 2         | Invalid year argument                        | `Error: Invalid year '<VALUE>'. Expected a 4-digit year (e.g., 2024).`                         |
| 2         | Future year                                  | `Error: Year <YEAR> is in the future. Cannot ingest data that does not exist yet.`             |
| 3         | SODA API rate limit (HTTP 429) after retries | `Error: SODA API rate limit exceeded. Retried 3 times. Try again later or set SODA_APP_TOKEN.` |
| 4         | Network / connection error                   | `Error: Could not connect to data.iowa.gov. Check your internet connection.`                   |
| 5         | Malformed JSON response                      | `Error: Received invalid JSON from SODA API. The response could not be parsed.`                |
| 6         | DuckDB write error                           | `Error: Failed to write to database at '<PATH>'. <DETAILS>`                                    |

## Failure Mode Details

### 1. Invalid Year Argument (exit code 2)

**Trigger**: `--year` value is not a 4-digit integer, or is not parseable as an integer.
**Behavior**: Validate before any API calls. Print error to stderr. Exit immediately.
**Example**: `pipeline ingest --year abc` → `Error: Invalid year 'abc'. Expected a 4-digit year (e.g., 2024).`

### 2. Future Year (exit code 2)

**Trigger**: `--year` value is a valid 4-digit integer but greater than the current calendar year.
**Behavior**: Validate before any API calls. Print error to stderr. Exit immediately.
**Example**: `pipeline ingest --year 2030` → `Error: Year 2030 is in the future. Cannot ingest data that does not exist yet.`

### 3. SODA API Rate Limit — HTTP 429 (exit code 3)

**Trigger**: API returns HTTP 429 on any page request.
**Behavior**: Retry up to 3 times with exponential backoff (2s, 4s, 8s). If all retries fail, print error to stderr and exit. No partial data is written — the transaction has not started yet (API fetch happens entirely before DB write).
**Recovery hint**: Message suggests setting `SODA_APP_TOKEN` env var.

### 4. Network / Connection Error (exit code 4)

**Trigger**: `httpx.ConnectError`, `httpx.TimeoutException`, or any `httpx.HTTPStatusError` with 5xx status.
**Behavior**: No retry for connection errors (they are unlikely to resolve quickly). Print error to stderr and exit. No partial data written.

### 5. Malformed JSON Response (exit code 5)

**Trigger**: API response body cannot be parsed as JSON, or parsed JSON is not a list of objects.
**Behavior**: Print error to stderr and exit. No partial data written.

### 6. DuckDB Write Error (exit code 6)

**Trigger**: Any exception during the DuckDB transaction (disk full, file locked, permission denied, etc.).
**Behavior**: Transaction rolls back automatically (DuckDB ACID). Print error with the database file path and exception details to stderr. Exit.

## Transaction Safety

The ingest pipeline follows a **fetch-all-then-write** pattern:

1. Fetch all pages from SODA API into memory (Polars DataFrame).
2. Only after all pages are fetched, open a DuckDB transaction.
3. DELETE existing rows for the year.
4. INSERT new rows from the DataFrame.
5. COMMIT.

If any error occurs during step 1, no database write happens. If any error occurs during steps 2–5, the transaction rolls back and the database is unchanged.

## Test Requirements per Failure Mode

| Failure Mode            | Test Type   | Description                                                                |
| ----------------------- | ----------- | -------------------------------------------------------------------------- |
| Invalid year            | Unit        | Pass `"abc"`, `"20"`, `"12345"` — assert exit code 2, correct message      |
| Future year             | Unit        | Pass current year + 1 — assert exit code 2, correct message                |
| HTTP 429                | Unit        | Mock httpx to return 429 three times — assert exit code 3, correct message |
| Connection error        | Unit        | Mock httpx to raise `ConnectError` — assert exit code 4, correct message   |
| Malformed JSON          | Unit        | Mock httpx to return `"not json"` — assert exit code 5, correct message    |
| DuckDB write error      | Unit        | Mock DuckDB execute to raise — assert exit code 6, correct message         |
| No records              | Unit        | Mock httpx to return `[]` — assert exit code 1, correct message            |
| Golden-file integration | Integration | 10-row fixture → full pipeline → assert DB rows and stdout summary         |
| Idempotency             | Integration | Run ingest twice with same fixture → assert row count unchanged            |
