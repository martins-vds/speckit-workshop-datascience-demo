# Contract: CLI Output

**Feature**: `001-liquor-sales-ingest` | **Date**: 2026-06-02

## Command Signature

```
pipeline ingest --year <YYYY>
```

## Success Output (exit code 0)

Printed to **stdout**, one line per item:

```
Fetching Iowa Liquor Sales for <YEAR>...
  Page 1: 50000 records
  Page 2: 50000 records
  Page 3: 12345 records
Ingestion complete for <YEAR>.
  Records fetched:  112345
  Records stored:   112345
  Quality issues:   42
```

### Field definitions

| Field             | Meaning                                                                                        |
| ----------------- | ---------------------------------------------------------------------------------------------- |
| `Records fetched` | Total rows received from the SODA API across all pages                                         |
| `Records stored`  | Total rows inserted into DuckDB (always equals fetched — quality rows are stored, not dropped) |
| `Quality issues`  | Count of rows where `sale_dollars` is null or ≤ 0                                              |

### Invariant

`Records fetched` always equals `Records stored`. Quality-issue rows are stored but counted separately.

## Dry Run / No Records Found (exit code 1)

When the API returns zero records for a valid year:

```
No records found for <YEAR>.
```

Printed to **stderr**. Exit code **1**.

## Progress Output

Page progress lines (`Page N: NNNNN records`) are printed to stdout as each page is fetched. This gives the user visibility into long-running ingests.

## Output Destination

| Stream   | Content                         |
| -------- | ------------------------------- |
| `stdout` | Progress lines, success summary |
| `stderr` | All error messages              |
