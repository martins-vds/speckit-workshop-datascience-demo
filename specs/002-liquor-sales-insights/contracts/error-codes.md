# Contract: Error Codes

**Feature**: `002-liquor-sales-insights` | **Date**: 2026-06-03

## Exit Codes

| Code | Condition             | Stderr Message                                                                     |
| ---- | --------------------- | ---------------------------------------------------------------------------------- |
| 0    | Success               | (none — output to stdout)                                                          |
| 1    | No data for year      | `Error: no data for {YEAR}. Run 'pipeline ingest --year {YEAR}' first.`            |
| 2    | Invalid year argument | `Error: Invalid year '{raw}'. Expected a 4-digit year (e.g., 2024).`               |
| 2    | Future year           | `Error: Year {YEAR} is in the future. Cannot ingest data that does not exist yet.` |
| 6    | DuckDB read error     | `Error: Failed to read from database at '{DUCKDB_PATH}'. {exception_message}`      |
| 7    | File write error      | `Error: Failed to write output files. {exception_message}`                         |

## Notes

- Exit codes 2 (invalid year, future year) are handled by the shared `_validate_year()` function — same as the ingest command.
- Exit code 1 matches the ingest command's "no records" semantics.
- Exit code 6 reuses the existing DB error code from feature 001.
- Exit code 7 is new — covers both JSON write and HTML write failures (e.g., disk full, permission denied).
- Exit codes 3, 4, 5 (SODA API errors) are not applicable — insights never calls the SODA API.
