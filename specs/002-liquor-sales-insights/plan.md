# Implementation Plan: Liquor Sales Insights

**Branch**: `002-liquor-sales-insights` | **Date**: 2026-06-03 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `specs/002-liquor-sales-insights/spec.md`

## Summary

Add a `pipeline insights --year <YEAR>` CLI command that queries the existing DuckDB `sales` table for a given year, computes aggregate statistics (summary, top sellers, top counties, monthly trend, quality breakdown), writes a pretty-printed JSON report to `output/insights_<YEAR>.json`, generates a self-contained Plotly HTML chart to `output/charts_<YEAR>.html`, and prints a plain-text summary to stdout. No SODA API calls — reads only from the local database.

## Technical Context

**Language/Version**: Python ≥ 3.11  
**Primary Dependencies**: duckdb, polars, plotly (new), python-dotenv (existing)  
**Storage**: DuckDB — read-only queries against the existing `sales` table  
**Testing**: pytest  
**Target Platform**: Linux / macOS CLI  
**Project Type**: CLI data pipeline (extension of existing `pipeline` tool)  
**Performance Goals**: Complete insights generation in under 30 seconds for a full year (~300k rows)  
**Constraints**: Plotly HTML must be self-contained (offline, no CDN). No modification of existing ingest/soda/transform code.  
**Scale/Scope**: Single-year analysis, single `sales` table, 2 new source modules + CLI wiring

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle                      | Status | Notes                                                                                                                                                       |
| ------------------------------ | ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------- |
| I. Code Quality                | ✅ PASS | New modules (`insights.py`, `charts.py`) follow single-responsibility. No existing code modified. Constants externalized in config.                         |
| II. Testing Standards          | ✅ PASS | Golden-file integration test using existing fixture, unit tests per module, JSON schema validation test. Tests written before implementation.               |
| III. Data Pipeline Reliability | ✅ PASS | Read-only queries — no mutation risk. Deterministic output for same input. Missing data handled explicitly (exit 1).                                        |
| IV. CLI Usability              | ✅ PASS | `--help` documentation, errors to stderr, normal output to stdout, non-zero exit on failure, JSON output is machine-parseable.                              |
| V. Correctness Requirements    | ✅ PASS | SQL aggregations validated against golden-file fixture with pre-computed expected values. Column types validated. Revenue figures unmodified (no rounding). |

All gates pass. No violations to justify.

## Project Structure

### Documentation (this feature)

```text
specs/002-liquor-sales-insights/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── duckdb-queries.md
│   ├── json-schema.md
│   ├── plotly-charts.md
│   ├── cli-output.md
│   └── error-codes.md
└── tasks.md             # Phase 2 output (/speckit.tasks)
```

### Source Code (repository root)

```text
src/pipeline/
├── __init__.py          # existing
├── __main__.py          # existing
├── cli.py               # modified: add `insights` subcommand
├── config.py            # existing (reuse DUCKDB_PATH)
├── db.py                # existing (reuse get_connection)
├── soda_client.py       # existing (NOT modified)
├── transform.py         # existing (NOT modified)
├── insights.py          # NEW: DuckDB queries + JSON assembly
└── charts.py            # NEW: Plotly chart generation

tests/
├── test_insights.py     # NEW: unit tests for insights.py
├── test_charts.py       # NEW: unit tests for charts.py
├── test_insights_integration.py  # NEW: golden-file integration test
├── test_insights_errors.py       # NEW: error condition tests
└── fixtures/
    └── soda_2020_10rows.json     # existing (reused)

output/                  # NEW: created at runtime, gitignored
├── insights_<YEAR>.json
└── charts_<YEAR>.html
```

**Structure Decision**: Extends the existing single-project layout. Two new modules in `src/pipeline/` (one for queries/data, one for charts) and four new test files. The `output/` directory is runtime-generated and gitignored.

## Complexity Tracking

No constitution violations. No complexity justifications needed.
