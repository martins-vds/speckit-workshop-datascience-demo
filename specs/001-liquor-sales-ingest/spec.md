# Feature Specification: Iowa Liquor Sales Ingest

**Feature Branch**: `001-liquor-sales-ingest`  
**Created**: 2026-06-02  
**Status**: Draft  
**Input**: User description: "Build a command-line data pipeline called Iowa Liquor Sales Ingest that lets a data analyst fetch and locally store historical Iowa Liquor Sales records by calendar year."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Ingest a Year of Sales Data (Priority: P1)

A data analyst wants to load all Iowa liquor sales records for a specific calendar year into a local database so they can query the data with any standard SQL tool. They run a single command (`pipeline ingest --year 2024`), wait for it to complete, and receive a plain-text summary confirming how many records were fetched, stored, and flagged for data quality issues.

**Why this priority**: This is the core value proposition — without ingestion, no other feature is useful. A single successful ingest proves the pipeline works end-to-end.

**Independent Test**: Run `pipeline ingest --year 2023` on a clean machine and verify that (a) the command exits with code 0, (b) a summary prints showing records fetched, stored, and flagged, and (c) a SQL tool can connect to the local database and query the loaded records.

**Acceptance Scenarios**:

1. **Given** no local database exists, **When** the analyst runs `pipeline ingest --year 2024`, **Then** the tool creates a local database file, fetches all 2024 sales records from the Iowa public data portal, stores them, and prints a summary showing records fetched, records stored, and records with data quality issues.
2. **Given** the analyst runs `pipeline ingest --year 2024` and the year has already been loaded, **When** the command completes, **Then** the total record count for 2024 in the database remains unchanged (no duplicates) and the summary reflects this.
3. **Given** the analyst runs `pipeline ingest --year 2024`, **When** some records contain data quality issues (e.g., missing or negative sale amounts), **Then** those records are still stored but the summary separately counts and reports the number of records with quality issues.

---

### User Story 2 - List Previously Loaded Years (Priority: P2)

A data analyst wants to see which years have already been loaded into the local database so they know what data is available for querying without having to write SQL. They run `pipeline list-years` and receive a plain-text list of loaded years along with record counts.

**Why this priority**: This is a convenience feature that helps the analyst understand the current state of their local data. It supports decision-making about which years still need to be ingested.

**Independent Test**: After ingesting data for two different years, run `pipeline list-years` and verify the output lists both years with their respective record counts.

**Acceptance Scenarios**:

1. **Given** data for years 2022 and 2023 has been ingested, **When** the analyst runs `pipeline list-years`, **Then** the output lists both years with the number of records stored for each.
2. **Given** no data has been ingested, **When** the analyst runs `pipeline list-years`, **Then** the output displays a message indicating no data has been loaded yet.

---

### User Story 3 - Remove a Year's Data (Priority: P3)

A data analyst wants to remove all records for a specific year from the local database, either to free disk space or to re-ingest corrected data. They run `pipeline drop-year --year 2024` and the tool deletes all records for that year and confirms the deletion.

**Why this priority**: This supports data maintenance and correction workflows. It is less critical than ingestion and listing but enables re-ingestion scenarios.

**Independent Test**: After ingesting 2024 data, run `pipeline drop-year --year 2024`, then run `pipeline list-years` and verify 2024 no longer appears.

**Acceptance Scenarios**:

1. **Given** data for 2024 has been ingested, **When** the analyst runs `pipeline drop-year --year 2024`, **Then** all 2024 records are removed from the database and the tool prints a confirmation message with the number of records deleted.
2. **Given** no data for 2025 exists in the database, **When** the analyst runs `pipeline drop-year --year 2025`, **Then** the tool prints a message indicating no data was found for that year and exits with code 0.

---

### User Story 4 - Error Handling and Diagnostics (Priority: P2)

A data analyst encounters an error condition (network failure, invalid year, data portal unavailable) and needs a clear, actionable error message so they can resolve the issue or report it. The tool exits with a non-zero exit code and prints a plain-text error message describing what went wrong.

**Why this priority**: Reliable error reporting is essential for a command-line tool that analysts run independently. Without clear errors, users cannot self-diagnose problems.

**Independent Test**: Run `pipeline ingest --year 1849` (a year with no data) and verify the tool exits with a non-zero code and prints a meaningful error message.

**Acceptance Scenarios**:

1. **Given** the analyst provides an invalid year (e.g., a non-numeric value or a year outside the range of available data), **When** they run `pipeline ingest --year abc`, **Then** the tool exits with a non-zero code and prints a clear error message explaining the input is invalid.
2. **Given** the Iowa data portal is unreachable, **When** the analyst runs `pipeline ingest --year 2024`, **Then** the tool exits with a non-zero code and prints a message indicating the data source could not be reached.

---

### Edge Cases

- What happens when the analyst requests a year in the future (e.g., 2030)? The tool should reject the request with a clear message.
- What happens when network connectivity is lost mid-download? The tool should not leave partial or corrupted data in the database; it should roll back any incomplete ingest and report the failure.
- What happens when the local database file is locked by another process? The tool should report the conflict clearly rather than silently failing.
- What happens when the disk is full during ingestion? The tool should detect the write failure, roll back the incomplete transaction, and report the error.
- What happens when the data portal returns zero records for a valid year? The tool should report that no records were found rather than silently succeeding with an empty ingest.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST provide a `pipeline ingest --year <YYYY>` command that fetches all Iowa Liquor Sales records for the specified calendar year from the Iowa public data portal and stores them in a local database file.
- **FR-002**: System MUST print a plain-text summary after each ingest run showing: number of records fetched from the source, number of records stored in the database, and number of records with data quality issues.
- **FR-003**: System MUST define data quality issues as records with missing or negative sale amounts, and count these separately in the summary output.
- **FR-004**: System MUST guarantee idempotent ingestion — re-running `pipeline ingest --year <YYYY>` for a year that has already been loaded does not create duplicate records.
- **FR-005**: System MUST provide a `pipeline list-years` command that displays all years currently loaded in the local database along with the record count for each year.
- **FR-006**: System MUST provide a `pipeline drop-year --year <YYYY>` command that removes all records for the specified year from the local database and confirms the number of records deleted.
- **FR-007**: System MUST exit with a non-zero exit code and print a clear plain-text error message on any error condition (invalid input, network failure, data source unavailable, disk errors).
- **FR-008**: System MUST validate the `--year` argument as a four-digit calendar year that is not in the future.
- **FR-009**: System MUST use transactional writes so that a failed or interrupted ingest does not leave partial data in the database.
- **FR-010**: System MUST store data in a local database file format that can be queried with standard SQL tools.

### Key Entities

- **Sales Record**: A single liquor sale transaction from the Iowa data portal. Key attributes include: date of sale, store information, item description, bottle volume, quantity sold, sale amount (dollars), and state bottle cost.
- **Ingest Year**: A calendar year identifier used to partition and manage data in the local database. Each year's data is independently ingestable, listable, and removable.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Running `pipeline ingest --year 2024` completes without error and prints a row count.
- **SC-002**: Running the same ingest command again for the same year does not increase the row count in the database (idempotent).
- **SC-003**: A data analyst unfamiliar with the codebase can follow the quickstart documentation and run their first ingest in under 5 minutes.
- **SC-004**: The tool exits with a non-zero code and a clear plain-text message on any error condition.
- **SC-005**: After ingestion, an analyst can connect to the local database file with any standard SQL tool and run queries against the loaded records.
- **SC-006**: The `list-years` command accurately reports all loaded years and their record counts within 2 seconds.
- **SC-007**: The `drop-year` command removes all records for the specified year and confirms deletion within 10 seconds for a typical year's data volume.

## Assumptions

- The Iowa Liquor Sales dataset is publicly available through the Iowa public data portal and can be accessed programmatically without authentication.
- The data portal provides an API or downloadable format that supports filtering by calendar year.
- The analyst has a working internet connection during the ingest operation (offline querying is supported after ingestion).
- The analyst's machine has sufficient disk space to store one or more years of sales data locally.
- The tool is intended for single-user, single-machine use — no concurrent access coordination is required.
- Data quality issues are limited to missing or negative sale amounts for v1; additional quality checks may be added in future versions.
- The tool will be run from a command line on Linux, macOS, or Windows.

## Non-Goals (Out of Scope for v1)

- Dashboards, charts, or any visual output
- Streaming or near-real-time ingestion
- Multi-user access or authentication
- Uploading to any cloud storage or remote database
- Scheduling or automated runs
- Merging or transforming data across multiple years
