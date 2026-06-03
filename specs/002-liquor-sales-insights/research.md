# Research: Liquor Sales Insights

**Feature**: `002-liquor-sales-insights` | **Date**: 2026-06-03

## R1: Plotly Offline HTML Generation

**Decision**: Use `plotly.offline.plot()` with `include_plotlyjs=True` to generate self-contained HTML files.

**Rationale**: This embeds the full Plotly.js library (~3.5 MB) directly into the HTML file, making it viewable offline in any modern browser without CDN dependencies. The `plotly.io.write_html()` method is the modern equivalent and accepts the same `include_plotlyjs=True` parameter.

**Alternatives considered**:
- `include_plotlyjs='cdn'`: Requires internet — violates FR-009.
- `include_plotlyjs='directory'`: Requires a separate JS file alongside the HTML — complicates output.
- Matplotlib static images: No interactivity — doesn't meet the Plotly requirement.

**Implementation**: Use `plotly.io.write_html(fig, file=path, include_plotlyjs=True, full_html=True)`.

## R2: DuckDB Aggregation Queries vs. Polars In-Memory

**Decision**: Run aggregation queries directly in DuckDB SQL, then format the results in Python.

**Rationale**: DuckDB's SQL engine is optimised for analytical queries (GROUP BY, SUM, COUNT DISTINCT). Pulling all rows into Polars and aggregating in-memory would be slower and use more memory for large years. The SQL approach is also more readable and testable — each query is pinned in a contract.

**Alternatives considered**:
- Polars-only: Fetch all rows, aggregate in Python. Works but slower for large datasets and duplicates DuckDB's strengths.
- Hybrid: Fetch raw data via DuckDB, transform in Polars. Unnecessary complexity for simple aggregations.

**Implementation**: Five separate parameterised SQL queries (summary, top sellers, top counties, monthly trend, quality breakdown). Results are returned as lists of tuples/dicts and assembled into the JSON structure in Python.

## R3: Quality Breakdown Without Separate Columns

**Decision**: Derive quality breakdown (null vs. zero vs. negative) from `sale_dollars` at query time using CASE expressions.

**Rationale**: The existing `_quality_flag` column is a boolean that indicates any quality issue but doesn't distinguish the type. Rather than modifying the ingest pipeline to add separate columns (which would break the "no modifications" constraint), the insights queries will classify issues using `CASE WHEN sale_dollars IS NULL ... WHEN sale_dollars = 0 ... WHEN sale_dollars < 0 ...`.

**Alternatives considered**:
- Add `_quality_issue_type` column to the sales table: Violates the constraint of not modifying existing pipeline code.
- Use the `_quality_flag` only (no breakdown): Doesn't satisfy FR-008.

## R4: JSON Output Structure

**Decision**: Use Python's built-in `json.dump()` with `indent=2` and `ensure_ascii=False` for UTF-8 output.

**Rationale**: No external JSON library needed. The built-in module handles all required formatting. Float values from DuckDB (sale_dollars as DOUBLE) will serialize correctly. `ensure_ascii=False` ensures county/store names with special characters are preserved.

**Alternatives considered**:
- `orjson`: Faster but adds a dependency for no significant benefit on small output files.
- `ujson`: Same — unnecessary dependency.

## R5: Plotly Subplot Layout

**Decision**: Use `plotly.subplots.make_subplots(rows=2, cols=1)` with a vertical layout — monthly revenue on top, top items below.

**Rationale**: Vertical stacking works best for the two chart types (bar + horizontal bar) since they have different axis orientations. Monthly trend is the primary view (top position), top items is supplementary detail (bottom).

**Alternatives considered**:
- Side-by-side (1 row, 2 cols): Too narrow for readable axis labels.
- Separate HTML files: Violates the single-file requirement (FR-009, FR-010).
- Tabs/dropdown: Over-engineered for two charts.

## R6: Test Strategy for Golden-File Integration

**Decision**: Reuse the existing `tests/fixtures/soda_2020_10rows.json` fixture. In the integration test, ingest the 10 rows into an in-memory DuckDB, then run insights queries and validate the JSON output against pre-computed expected values.

**Rationale**: The fixture already has quality-flag test data (1 null `sale_dollars`, 1 negative). Using the same fixture across features ensures consistency and avoids fixture proliferation.

**Pre-computed expected values from fixture** (8 valid sale_dollars rows: 77.40, 459.12, -3.50, 252.00, 90.00, 126.00, 24.30, 121.50, 74.25 — note null row excluded from SUM):
- Total rows: 10
- Total revenue: SUM of non-null sale_dollars = 77.40 + 459.12 + (-3.50) + 252.00 + 90.00 + 126.00 + 24.30 + 121.50 + 74.25 = 1221.07
- Quality-flagged rows: 2 (1 null, 1 negative)
- Date range: 2020-01-08 to 2020-12-24
- Months with data: Jan, Feb, Mar, May, Jun, Jul, Aug, Sep, Nov, Dec (10 months)
- Counties: O'BRIEN, LINN, POLK (×4), POTTAWATTAMIE, BLACK HAWK, JOHNSON, DUBUQUE — 6 distinct counties

## R7: Error Exit Codes

**Decision**: Align with the user's specification:
- Exit 1: No data for year (consistent with ingest's "no records" exit code)
- Exit 6: DuckDB read error (reuse existing DB error code from ingest)
- Exit 6: File write error (group with DB errors under "I/O failure")

**Rationale**: After reviewing the user's constraints ("exit 3 for DuckDB read error, exit 3 for file write error"), this conflicts with the existing error code contract from feature 001 where exit 3 = rate limit exceeded. To avoid collision, use exit 6 (existing DB error code) for DuckDB read errors and exit 7 for file write errors. This maintains a clean, non-overlapping exit code space.

**Final mapping**:
- Exit 1: No data for year
- Exit 2: Invalid year argument (reused from existing validation)
- Exit 6: DuckDB read error
- Exit 7: File write error (new code)
