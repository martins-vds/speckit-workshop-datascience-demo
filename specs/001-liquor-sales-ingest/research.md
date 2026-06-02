# Research: Iowa Liquor Sales Year-based Incremental Ingestion

**Date**: 2026-06-02 | **Feature**: `001-liquor-sales-ingest`

## 1. SODA API Behavior

### Decision: Year-scoped pagination via `$where` + `$limit`/`$offset`

**Rationale**: The Iowa Liquor Sales dataset is exposed via the Socrata Open Data API (SODA) at `https://data.iowa.gov/resource/m3tr-qhgy.json`. The API returns JSON arrays. A bare `$offset` across the full dataset is unreliable for large datasets (records can shift between pages). Instead, we scope each request to a single year using `$where=date between 'YYYY-01-01T00:00:00' and 'YYYY-12-31T23:59:59'` and then paginate within that year using `$limit=50000&$offset=N`.

**Alternatives considered**:
- `sodapy` library: Rejected per tech stack constraint (httpx only).
- CSV download: Rejected — would require intermediate files on disk, violating the constitution.
- `$order` without `$where`: Rejected — bare offset pagination across the full dataset is banned by the constitution and unreliable for large datasets.

### Key API facts

- **Default limit**: 1,000 rows per request if `$limit` not specified.
- **Maximum limit**: 50,000 rows per request (v2.0 endpoints). The Iowa dataset uses a v2.0 endpoint.
- **App token**: Passed via `X-App-Token` HTTP header. Without it, throttling is IP-based and aggressive. With it, per-app throttling with higher ceiling.
- **Rate limiting**: HTTP 429 response when throttled. No `Retry-After` header is guaranteed.
- **Pagination termination**: When a response returns fewer rows than `$limit`, pagination is complete.

## 2. Dataset Column Schema

### Decision: Select 18 business columns, exclude computed/geo columns

**Rationale**: The raw API response includes `store_location` (GeoJSON point) and several `:@computed_region_*` columns that are Socrata-internal. These are excluded from ingestion. We select only the business-relevant columns.

**Columns selected** (from live API response):

| API Field             | Description                    | Raw Type               |
| --------------------- | ------------------------------ | ---------------------- |
| `invoice_line_no`     | Unique invoice+line identifier | string                 |
| `date`                | Sale date                      | string (ISO timestamp) |
| `store`               | Store number                   | string                 |
| `name`                | Store name                     | string                 |
| `address`             | Store address                  | string                 |
| `city`                | City                           | string                 |
| `zipcode`             | ZIP code                       | string                 |
| `county_number`       | County FIPS code               | string                 |
| `county`              | County name                    | string                 |
| `category`            | Category code                  | string                 |
| `category_name`       | Category description           | string                 |
| `vendor_no`           | Vendor number                  | string                 |
| `vendor_name`         | Vendor name                    | string                 |
| `itemno`              | Item number                    | string                 |
| `im_desc`             | Item description               | string                 |
| `pack`                | Pack size                      | string                 |
| `bottle_volume_ml`    | Bottle volume in ml            | string                 |
| `state_bottle_cost`   | State cost per bottle          | string                 |
| `state_bottle_retail` | State retail per bottle        | string                 |
| `sale_bottles`        | Bottles sold                   | string                 |
| `sale_dollars`        | Total sale amount              | string                 |
| `sale_liters`         | Liters sold                    | string                 |
| `sale_gallons`        | Gallons sold                   | string                 |

**Excluded columns**: `store_location`, `:@computed_region_*`

## 3. Polars Type Casting Strategy

### Decision: Cast numeric strings at read time; flag but keep quality issues

**Rationale**: All SODA JSON values arrive as strings. We must cast numeric and date fields to proper types for correct SQL storage and querying. Rows with `sale_dollars` that is null or ≤ 0 are flagged in a boolean column `_quality_flag` but never dropped — per constitution principle III (no silent data loss).

**Casting plan**:

| Column                | Target Polars Type      | Cast Method                               |
| --------------------- | ----------------------- | ----------------------------------------- |
| `date`                | `Datetime`              | `str.to_datetime("%Y-%m-%dT%H:%M:%S%.f")` |
| `store`               | `Utf8` (keep as string) | No cast needed                            |
| `pack`                | `Int32`                 | `cast(pl.Int32)`                          |
| `bottle_volume_ml`    | `Int32`                 | `cast(pl.Int32)`                          |
| `state_bottle_cost`   | `Float64`               | `cast(pl.Float64)`                        |
| `state_bottle_retail` | `Float64`               | `cast(pl.Float64)`                        |
| `sale_bottles`        | `Int32`                 | `cast(pl.Int32)`                          |
| `sale_dollars`        | `Float64`               | `cast(pl.Float64)`                        |
| `sale_liters`         | `Float64`               | `cast(pl.Float64)`                        |
| `sale_gallons`        | `Float64`               | `cast(pl.Float64)`                        |

**Quality flag logic**: `_quality_flag = (sale_dollars.is_null()) | (sale_dollars <= 0)`

**Alternatives considered**:
- Drop quality-issue rows: Rejected — violates constitution principle III (silent data loss forbidden).
- Separate quality table: Rejected — over-engineering for v1; a boolean flag column is sufficient.

## 4. DuckDB Upsert Strategy

### Decision: DELETE-then-INSERT within a single transaction

**Rationale**: DuckDB does not support `INSERT ... ON CONFLICT UPDATE` with the same ergonomics as PostgreSQL. The simplest idempotent strategy is: within a single transaction, `DELETE FROM sales WHERE year(date) = ?` then `INSERT INTO sales SELECT * FROM polars_df`. This is safe because we always fetch the complete year before deleting — there is no window where data is lost.

**Alternatives considered**:
- `INSERT OR REPLACE`: DuckDB doesn't support this syntax natively for bulk operations from DataFrames.
- `MERGE`/`UPSERT`: More complex and not needed — we always re-fetch the full year.
- Append-only with deduplication view: Over-engineering; DELETE+INSERT is simpler and idempotent.

## 5. httpx Client Configuration

### Decision: Sync httpx client with timeout and retry for 429

**Rationale**: httpx sync client matches the simple CLI pattern (no async). We set a 30-second timeout per request. On HTTP 429 (rate limit), we retry up to 3 times with exponential backoff (2s, 4s, 8s). All other HTTP errors raise immediately.

**Alternatives considered**:
- Async httpx: Rejected — unnecessary complexity for sequential page fetches.
- `requests` library: Rejected — per tech stack constraint.
- No retry: Rejected — SODA rate limiting is common enough to warrant basic retry.

## 6. Testing Strategy

### Decision: Golden-file integration test + unit tests per failure mode + idempotency test

**Rationale**: Per user requirements and constitution principle II.

- **Golden-file integration test**: 10-row JSON fixture from 2020 dataset. Mock httpx to return fixture data. Assert end-to-end: CLI runs, DuckDB contains expected rows, summary output matches expected format.
- **Unit tests per failure mode**: HTTP 429, connection error, malformed JSON, DuckDB write error, invalid year argument, future year.
- **Idempotency test**: Run ingest twice with same fixture, assert row count is unchanged.

**Alternatives considered**:
- Live API tests: Rejected — violates constitution principle II (test data must be deterministic, never rely on external sources).
- Snapshot testing: Considered but golden-file with explicit assertions is clearer.
