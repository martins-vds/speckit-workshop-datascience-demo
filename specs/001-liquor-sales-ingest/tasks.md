# Tasks: Iowa Liquor Sales Year-based Incremental Ingestion

**Input**: Design documents from `/specs/001-liquor-sales-ingest/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Included — explicitly required by feature specification (golden-file integration test, unit tests per failure mode, idempotency test).

**Scope**: Only the `pipeline ingest --year <YEAR>` subcommand per plan.md. `list-years` (US2) and `drop-year` (US3) are deferred.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US4)
- Include exact file paths in descriptions

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Project initialization, packaging, and directory structure

- [X] T001 Create project directory structure: `src/pipeline/`, `tests/fixtures/`, `data/`
- [X] T002 Create `pyproject.toml` with dependencies (httpx, polars, duckdb, python-dotenv) and `[project.scripts] pipeline = "pipeline.cli:main"` entrypoint
- [X] T003 [P] Create `.env.example` with `SODA_APP_TOKEN` and `DUCKDB_PATH=./data/iowa_liquor.duckdb`
- [X] T004 [P] Create `src/pipeline/__init__.py` (empty package init)
- [X] T005 [P] Create `src/pipeline/__main__.py` with `from pipeline.cli import main; main()` for `python -m pipeline` support

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core modules that ALL user story tasks depend on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T006 Implement config loading in `src/pipeline/config.py` — load `.env` via python-dotenv, expose `SODA_APP_TOKEN` (optional), `DUCKDB_PATH` (default `./data/iowa_liquor.duckdb`), `SODA_BASE_URL`, `PAGE_SIZE=50000`
- [X] T007 Implement SODA API client in `src/pipeline/soda_client.py` — httpx sync client with year-scoped `$where` pagination, `$limit=50000`, `$order=invoice_line_no`, `X-App-Token` header, retry on HTTP 429 (3 retries, exponential backoff 2s/4s/8s), page-by-page progress printing to stdout per CLI output contract
- [X] T008 Implement Polars transform pipeline in `src/pipeline/transform.py` — accept list of dicts, build LazyFrame, drop `store_location` and `:@computed_region_*` columns, cast columns per research.md type mapping, compute `_quality_flag = (sale_dollars.is_null()) | (sale_dollars <= 0)`, return collected DataFrame and quality count
- [X] T009 Implement DuckDB operations in `src/pipeline/db.py` — `ensure_schema()` to CREATE TABLE IF NOT EXISTS per data-model.md DDL, `upsert_year(conn, year, df)` to DELETE+INSERT in a single transaction, `get_connection(path)` to open/return DuckDB connection

**Checkpoint**: Foundation ready — user story implementation can now begin

---

## Phase 3: User Story 1 — Ingest a Year of Sales Data (Priority: P1) 🎯 MVP

**Goal**: Run `pipeline ingest --year 2024` to fetch all records for a year from SODA API, transform via Polars, upsert into DuckDB, and print a summary.

**Independent Test**: Run `pipeline ingest --year 2023` on a clean machine and verify exit code 0, summary output, and queryable data in DuckDB.

### Tests for User Story 1

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T010 [P] [US1] Create golden-file fixture `tests/fixtures/soda_2020_10rows.json` — 10 representative rows including at least 1 row with null `sale_dollars` and 1 row with negative `sale_dollars` for quality flag testing
- [X] T011 [P] [US1] Write unit tests for SODA client in `tests/test_soda_client.py` — mock httpx to test: single-page fetch, multi-page pagination (response with 50000 rows then < 50000), empty response returns empty list, HTTP 429 retry logic (succeed after 2 retries), HTTP 429 exhaustion (3 failures → raises), connection error raises, malformed JSON raises
- [ ] T012 [P] [US1] Write unit tests for Polars transform in `tests/test_transform.py` — test: correct type casting of all numeric/date columns, `_quality_flag` is True when `sale_dollars` is null, `_quality_flag` is True when `sale_dollars` ≤ 0, `_quality_flag` is False for valid rows, unwanted columns (`store_location`, computed) are dropped, row count preserved (no rows dropped)
- [ ] T013 [P] [US1] Write unit tests for DuckDB operations in `tests/test_db.py` — test: `ensure_schema()` creates table on fresh DB, `upsert_year()` inserts rows correctly, `upsert_year()` deletes old rows for same year before inserting (idempotency), transaction rolls back on simulated error
- [X] T014 [P] [US1] Write golden-file integration test in `tests/test_ingest_integration.py` — mock httpx to return `soda_2020_10rows.json`, run full pipeline against in-memory DuckDB, assert: exit code 0, stdout contains correct `Records fetched`, `Records stored`, `Quality issues` counts, DB contains exactly 10 rows, `_quality_flag` set correctly
- [ ] T015 [P] [US1] Write idempotency test in `tests/test_idempotency.py` — run integration pipeline twice with same fixture, assert row count unchanged after second run

### Implementation for User Story 1

- [ ] T016 [US1] Implement CLI entrypoint in `src/pipeline/cli.py` — argparse with `ingest` subcommand, `--year` argument, year validation (4-digit integer, not in future), call orchestration: validate → fetch → transform → upsert → print summary. Wire exit codes per error-codes contract. Errors to stderr, progress and summary to stdout per cli-output contract.

**Checkpoint**: At this point, `pipeline ingest --year <YEAR>` should be fully functional and all tests should pass

---

## Phase 4: User Story 4 — Error Handling and Diagnostics (Priority: P2)

**Goal**: Ensure all error conditions produce clear, actionable messages with correct exit codes per the error-codes contract.

**Independent Test**: Run `pipeline ingest --year abc` and verify non-zero exit code and meaningful error message to stderr.

### Tests for User Story 4

- [X] T017 [P] [US4] Write CLI error handling tests in `tests/test_cli_errors.py` — test each failure mode per error-codes contract: invalid year `"abc"` → exit 2, future year → exit 2, no records → exit 1. Verify exact error message format and stderr output.

### Implementation for User Story 4

- [ ] T018 [US4] Verify and harden error propagation in `src/pipeline/cli.py` — ensure httpx errors map to exit codes 3/4/5 per contract, DuckDB errors map to exit code 6, all error messages match the exact format in `contracts/error-codes.md`, all errors print to stderr

**Checkpoint**: All error scenarios tested and producing correct exit codes and messages

---

## Phase 5: Polish & Cross-Cutting Concerns

**Purpose**: Validation, documentation, and final quality checks

- [X] T019 [P] Add `.gitignore` entries for `data/*.duckdb`, `.env`, `__pycache__/`, `*.egg-info/`
- [X] T020 Run quickstart.md validation — follow quickstart.md steps end-to-end on a clean virtualenv, verify all commands work as documented
- [X] T021 Verify CLI `--help` output is clear and documents the `ingest` subcommand and `--year` argument

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion — BLOCKS all user stories
- **User Story 1 (Phase 3)**: Depends on Foundational phase completion
- **User Story 4 (Phase 4)**: Depends on User Story 1 (error paths build on the working pipeline)
- **Polish (Phase 5)**: Depends on US1 and US4 being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) — core value, MVP
- **User Story 4 (P2)**: Can start after US1 — error handling validates and hardens the working pipeline
- **User Story 2 (P2)**: DEFERRED per plan.md scope
- **User Story 3 (P3)**: DEFERRED per plan.md scope

### Within Each User Story

- Tests MUST be written and FAIL before implementation
- Foundation modules (soda_client, transform, db) before CLI orchestration
- Core implementation before error hardening

### Parallel Opportunities

- T003, T004, T005 can all run in parallel (Setup phase)
- T006, T007, T008, T009 are independent modules but share config patterns — T006 first, then T007/T008/T009 in parallel
- T010–T015 (US1 tests) can ALL run in parallel
- T017 (US4 tests) can run in parallel with US1 implementation

---

## Parallel Example: User Story 1

```text
# Write all US1 tests in parallel:
T010: Create golden-file fixture
T011: Unit tests for SODA client
T012: Unit tests for Polars transform
T013: Unit tests for DuckDB operations
T014: Golden-file integration test
T015: Idempotency test

# Then implement (sequential — CLI wires everything together):
T016: CLI entrypoint and orchestration
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001–T005)
2. Complete Phase 2: Foundational (T006–T009)
3. Complete Phase 3: User Story 1 tests (T010–T015) then implementation (T016)
4. **STOP and VALIDATE**: Run all tests, follow quickstart.md manually
5. MVP is shippable at this point

### Incremental Delivery

1. Setup + Foundational → Foundation ready
2. Add User Story 1 → Test independently → MVP! ✓
3. Add User Story 4 → Harden error handling → Production-ready for `ingest`
4. Polish → Documentation and cleanup
5. Future: Add User Stories 2 & 3 (list-years, drop-year) in a follow-up feature branch

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps task to specific user story for traceability
- All processing is in-memory via Polars lazy frames — no intermediate files on disk
- DuckDB file is created automatically on first ingest
- Commit after each task or logical group
- Stop at any checkpoint to validate the story independently
