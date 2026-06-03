# Tasks: Liquor Sales Year Insights Report

**Input**: Design documents from `/specs/002-liquor-sales-insights/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Tests**: Included — spec requires golden-file integration test, unit tests per module, JSON schema validation, and error condition tests (Constitution Principle II).

**Scope**: `pipeline insights --year <YEAR>` command only. No modification of existing ingest/soda/transform code.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US4)
- Include exact file paths in descriptions

## Phase 1: Setup

**Purpose**: Add Plotly dependency and create output directory gitignore entry

- [X] T001 Add `plotly` to `dependencies` in `pyproject.toml` and reinstall with `pip install -e .`
- [X] T002 [P] Add `output/` to `.gitignore`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core query and chart modules that all user stories depend on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 Implement DuckDB query functions in `src/pipeline/insights.py` — five functions matching contracts/duckdb-queries.md: `query_summary(conn, year)`, `query_top_sellers(conn, year, total_revenue)`, `query_top_counties(conn, year)`, `query_monthly_trend(conn, year)`, `query_quality_breakdown(conn, year)`. Each returns a dict/list matching the JSON schema. Include a top-level `generate_insights(conn, year)` that calls all five and assembles the full InsightsReport dict (with `year`, `generated_at`, and all sections).
- [X] T004 Implement Plotly chart generation in `src/pipeline/charts.py` — function `generate_charts(monthly_trend, top_sellers, year, output_path)` that creates a 2-row subplot figure per contracts/plotly-charts.md and writes self-contained HTML via `fig.write_html(path, include_plotlyjs=True, full_html=True)`.

**Checkpoint**: Foundation ready — user story implementation can now begin

---

## Phase 3: User Story 1 — Generate Year Insights Report (Priority: P1) 🎯 MVP

**Goal**: Run `pipeline insights --year 2020` to query DuckDB, produce `output/insights_2020.json` and `output/charts_2020.html`, and print a summary to stdout.

**Independent Test**: Ingest the 10-row fixture into an in-memory DuckDB, run insights, verify JSON structure, chart HTML file exists, and stdout summary matches contract.

### Tests for User Story 1

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T005 [P] [US1] Write unit tests for insights queries in `tests/test_insights.py` — load `tests/fixtures/soda_2020_10rows.json`, ingest into in-memory DuckDB via existing `db.ensure_schema` + `db.upsert_year`, then test: `query_summary` returns total_rows=10, total_revenue≈1221.07, quality_flagged_rows=2, date_range 2020-01-08 to 2020-12-24; `query_top_sellers` returns up to 10 items with correct pct_of_total; `query_top_counties` returns 6 counties ordered by revenue; `query_monthly_trend` returns 10 months ordered chronologically; `query_quality_breakdown` returns null=1, zero=0, negative=1
- [X] T006 [P] [US1] Write unit tests for chart generation in `tests/test_charts.py` — test: `generate_charts` creates an HTML file at the given path, file contains `plotlyjs`, file contains both subplot titles ("Monthly Revenue" and "Top 10 Items"), file size > 0
- [X] T007 [P] [US1] Write golden-file integration test in `tests/test_insights_integration.py` — ingest fixture into in-memory DuckDB, call `generate_insights` and `generate_charts`, validate: JSON file is valid and contains all required top-level keys (`year`, `generated_at`, `summary`, `top_sellers`, `top_counties`, `monthly_trend`, `quality_summary`), JSON schema constraints hold (top_sellers ≤ 10, monthly_trend ≤ 12, quality_summary.total_flagged = sum of breakdowns), HTML chart file exists and is self-contained (contains "plotly"), stdout summary matches cli-output contract format
- [X] T008 [P] [US1] Write JSON schema validation test in `tests/test_insights_integration.py` — validate field types (year is int, generated_at is string, summary.total_rows is int, top_sellers is list, each seller has item_description/total_revenue/bottles_sold/pct_of_total), validate pct_of_total is rounded to 2 decimal places, validate monthly_trend is ordered by calendar month

### Implementation for User Story 1

- [ ] T009 [US1] Wire `insights` subcommand into CLI in `src/pipeline/cli.py` — add `insights` parser with `--year` argument to `_build_parser()`, add `_run_insights(year)` function that: opens DuckDB connection via `get_connection(DUCKDB_PATH)`, calls `generate_insights(conn, year)`, creates `output/` directory via `os.makedirs("output", exist_ok=True)`, writes JSON via `json.dump` with `indent=2` and `ensure_ascii=False`, calls `generate_charts` for HTML output, prints stdout summary per cli-output contract, closes connection. Wire into `main()` dispatch.

**Checkpoint**: At this point, `pipeline insights --year <YEAR>` should be fully functional and all tests should pass

---

## Phase 4: User Story 2 — Handle Missing Year Data (Priority: P2)

**Goal**: When no data exists for the requested year, exit with code 1 and a clear error message.

**Independent Test**: Run `pipeline insights --year 2019` without ingesting 2019 data. Verify exit code 1 and stderr message.

### Tests for User Story 2

- [ ] T010 [P] [US2] Write error handling tests in `tests/test_insights_errors.py` — test: no data for year exits with code 1 and prints `Error: no data for {YEAR}. Run 'pipeline ingest --year {YEAR}' first.` to stderr; invalid year "abc" exits with code 2; future year exits with code 2; DuckDB read error exits with code 6; file write error (e.g., read-only directory) exits with code 7

### Implementation for User Story 2

- [ ] T011 [US2] Implement error handling in `src/pipeline/cli.py` `_run_insights()` — check if `summary["total_rows"] == 0` and exit 1 with correct message to stderr; wrap DuckDB connection/query in try/except for exit 6; wrap file writes in try/except for exit 7

**Checkpoint**: All error scenarios tested and producing correct exit codes and messages

---

## Phase 5: Polish & Cross-Cutting Concerns

**Purpose**: Validation, gitignore, and final quality checks

- [ ] T012 Run quickstart.md validation — follow quickstart.md steps end-to-end on existing virtualenv, verify all commands work as documented
- [ ] T013 Verify CLI `--help` output includes the `insights` subcommand and documents `--year` argument

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion (plotly installed) — BLOCKS all user stories
- **User Story 1 (Phase 3)**: Depends on Foundational phase completion
- **User Story 2 (Phase 4)**: Depends on User Story 1 (error paths build on the working pipeline)
- **Polish (Phase 5)**: Depends on US1 and US2 being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) — core value, MVP
- **User Story 2 (P2)**: Can start after US1 — error handling validates and hardens the working pipeline
- **User Story 3 (P3)**: Auto-create output directory — handled within US1's T009 (`os.makedirs("output", exist_ok=True)`), no separate phase needed

### Within Each User Story

- Tests MUST be written and FAIL before implementation
- Foundation modules (insights.py, charts.py) before CLI orchestration

### Parallel Opportunities

- T001 and T002 can run in parallel (Setup phase)
- T003 and T004 are independent modules — can run in parallel after Setup
- T005, T006, T007, T008 (US1 tests) can ALL run in parallel
- T010 (US2 tests) can run in parallel with US1 implementation

---

## Parallel Example: User Story 1

```text
# Write all US1 tests in parallel:
T005: Unit tests for insights queries
T006: Unit tests for chart generation
T007: Golden-file integration test
T008: JSON schema validation test

# Then implement (sequential — CLI wires everything together):
T009: CLI entrypoint and orchestration
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001–T002)
2. Complete Phase 2: Foundational (T003–T004)
3. Complete Phase 3: User Story 1 tests (T005–T008) then implementation (T009)
4. **STOP and VALIDATE**: Run all tests, follow quickstart.md manually
5. MVP is shippable at this point

### Incremental Delivery

1. Setup + Foundational → Foundation ready
2. Add User Story 1 → Test independently → MVP! ✓
3. Add User Story 2 → Harden error handling → Production-ready
4. Polish → Documentation and validation
5. User Story 3 (auto-create output dir) is handled inline within T009

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps task to specific user story for traceability
- All queries are read-only — no risk of data mutation
- The existing `tests/fixtures/soda_2020_10rows.json` fixture is reused (not duplicated)
- `generated_at` timestamp in JSON makes output non-deterministic — tests should either mock `datetime` or skip that field in comparison
- Commit after each task or logical group
- Stop at any checkpoint to validate the story independently
