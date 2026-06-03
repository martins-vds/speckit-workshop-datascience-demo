# Feature Specification: Liquor Sales Insights

**Feature Branch**: `002-liquor-sales-insights`  
**Created**: 2026-06-03  
**Status**: Draft  
**Input**: User description: "Add a `pipeline insights --year <YEAR>` command that analyses ingested Iowa Liquor Sales data for a given year and produces a structured JSON report and an interactive Plotly HTML chart."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Generate Year Insights Report (Priority: P1)

An analyst has already ingested a year of Iowa Liquor Sales data and now wants to understand that year's sales performance. They run `pipeline insights --year 2020` and receive two output files: a JSON file with structured summary data and an HTML file with interactive charts. They also see a plain-text summary printed to the terminal confirming what was generated.

**Why this priority**: This is the core value of the feature — without producing the report and charts, nothing else matters.

**Independent Test**: Run `pipeline insights --year 2020` after a successful ingest. Verify that `output/insights_2020.json` and `output/charts_2020.html` are created, the JSON is valid, the HTML renders charts in a browser, and the terminal prints a summary with total revenue, top item, and row count.

**Acceptance Scenarios**:

1. **Given** year 2020 data has been ingested into DuckDB, **When** the analyst runs `pipeline insights --year 2020`, **Then** `output/insights_2020.json` is created containing `summary`, `top_sellers`, `top_counties`, `monthly_trend`, and `quality_summary` sections.
2. **Given** year 2020 data has been ingested into DuckDB, **When** the analyst runs `pipeline insights --year 2020`, **Then** `output/charts_2020.html` is created as a self-contained HTML file with a monthly revenue bar chart and a top-10 items horizontal bar chart.
3. **Given** year 2020 data has been ingested into DuckDB, **When** the analyst runs `pipeline insights --year 2020`, **Then** stdout prints the paths to both generated files and key numbers (total revenue, top item, row count).
4. **Given** year 2020 data has been ingested and insights were previously generated, **When** the analyst runs `pipeline insights --year 2020` again, **Then** the output files are overwritten with fresh results.

---

### User Story 2 - Handle Missing Year Data (Priority: P2)

An analyst runs `pipeline insights --year 2019` but has not yet ingested data for that year. The command exits with a clear error message telling them to ingest first.

**Why this priority**: Graceful error handling is essential for usability but secondary to the core report generation.

**Independent Test**: Run `pipeline insights --year 2019` without ingesting 2019 data. Verify exit code 1 and the error message on stderr.

**Acceptance Scenarios**:

1. **Given** no data exists for year 2019 in DuckDB, **When** the analyst runs `pipeline insights --year 2019`, **Then** the command exits with code 1 and prints `Error: no data for 2019. Run 'pipeline ingest --year 2019' first.` to stderr.
2. **Given** no data exists for year 2019, **When** the analyst runs `pipeline insights --year 2019`, **Then** no output files are created.

---

### User Story 3 - Auto-create Output Directory (Priority: P3)

An analyst runs `pipeline insights --year 2020` on a fresh checkout where no `output/` directory exists yet. The directory is created automatically and reports are saved without error.

**Why this priority**: A minor convenience feature, but important for first-run experience.

**Independent Test**: Delete the `output/` directory, run `pipeline insights --year 2020`, and verify the directory is created and files are saved.

**Acceptance Scenarios**:

1. **Given** the `output/` directory does not exist, **When** the analyst runs `pipeline insights --year 2020`, **Then** the `output/` directory is created and both output files are saved to it.

---

### Edge Cases

- What happens when the year has only quality-flagged rows (all rows have null/zero/negative sale_dollars)? The report should still be generated with zeroed-out revenue figures and an empty top-sellers list.
- What happens when a year has fewer than 10 distinct items or counties? The top-sellers and top-counties lists should contain only the items/counties that exist (fewer than 10).
- What happens when a year has data for only one month? The monthly trend should contain a single entry for that month.
- What happens when the user provides an invalid year argument (e.g., "abc")? The existing year validation logic should reject it with exit code 2 (reused from the ingest command).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST accept a `pipeline insights --year <YEAR>` subcommand with the same year validation rules as the existing `ingest` command (4-digit integer, not in the future).
- **FR-002**: System MUST query the DuckDB database for all rows matching the requested year and exit with code 1 if no rows exist.
- **FR-003**: System MUST produce a JSON file at `output/insights_<YEAR>.json` that is valid, pretty-printed (indent 2), and UTF-8 encoded.
- **FR-004**: The JSON `summary` section MUST include: total rows, total revenue (sum of sale_dollars), count of quality-flagged rows, and the date range covered (earliest and latest date in the data).
- **FR-005**: The JSON `top_sellers` section MUST include the top 10 items ranked by total sale_dollars, each with item_description, total_revenue, bottles_sold, and percentage of the year's total revenue.
- **FR-006**: The JSON `top_counties` section MUST include the top 10 counties ranked by total sale_dollars, each with county name, total_revenue, and count of distinct stores.
- **FR-007**: The JSON `monthly_trend` section MUST include one entry per calendar month present in the data, each with month name, total_revenue, total_bottles, and transaction_count.
- **FR-008**: The JSON `quality_summary` section MUST group quality-flagged rows by issue type: null sale_dollars, zero sale_dollars, and negative sale_dollars.
- **FR-009**: System MUST produce a self-contained HTML file at `output/charts_<YEAR>.html` with no external CDN dependencies.
- **FR-010**: The HTML file MUST contain a bar chart of monthly revenue trend and a horizontal bar chart of top 10 items by revenue, rendered using Plotly subplots.
- **FR-011**: System MUST print a plain-text summary to stdout after generating files, including: paths to both files, total revenue, top item name, and total row count.
- **FR-012**: System MUST create the `output/` directory if it does not already exist.
- **FR-013**: The error message for missing year data MUST be: `Error: no data for <YEAR>. Run 'pipeline ingest --year <YEAR>' first.` printed to stderr.

### Key Entities

- **Year Summary**: Aggregate statistics for a single year of liquor sales — total rows, total revenue, quality issue count, date range.
- **Top Seller**: An item ranked by total revenue within a year — includes description, revenue, bottles sold, and revenue share.
- **Top County**: A county ranked by total revenue within a year — includes county name, revenue, and store count.
- **Monthly Trend**: Per-month aggregation of revenue, bottles sold, and transaction count.
- **Quality Summary**: Breakdown of data quality issues by type (null, zero, negative sale_dollars).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An analyst can generate a complete insights report for any ingested year in under 30 seconds.
- **SC-002**: The JSON output file passes validation against its documented schema with zero errors.
- **SC-003**: The HTML chart file opens in any modern browser and displays interactive charts without requiring an internet connection.
- **SC-004**: Running insights twice for the same year produces identical output (deterministic results).
- **SC-005**: 100% of error scenarios produce the correct exit code and a clear, actionable message.

## Non-Goals

- No interactive dashboards or web servers.
- No PDF or image export.
- No cross-year comparison (single year only).
- No modification of the existing ingest, list-years, or drop-year commands.

## Assumptions

- Data for the requested year has already been ingested via `pipeline ingest --year <YEAR>` before running insights.
- The DuckDB database schema matches the schema established by the ingest feature (feature 001).
- The `output/` directory is relative to the current working directory.
- Plotly is available as a dependency and will be added to the project's dependencies.
- The quality_flag column from the ingest pipeline is available to identify quality issues, but the specific breakdown (null vs. zero vs. negative) requires re-examining the underlying sale_dollars values.
- Revenue figures use the `sale_dollars` column as-is (no currency conversion or adjustment).
