# Implementation Plan: Iowa Liquor Sales Year-based Incremental Ingestion

**Branch**: `001-liquor-sales-ingest` | **Date**: 2026-06-02 | **Spec**: `specs/001-liquor-sales-ingest/spec.md`
**Input**: Feature specification from `/specs/001-liquor-sales-ingest/spec.md`
**Scope**: Only the `pipeline ingest --year <YEAR>` subcommand. `list-years` and `drop-year` are deferred.

## Summary

Build the `pipeline ingest --year <YEAR>` CLI command that fetches all Iowa Liquor Sales records for a given calendar year from the SODA API, processes them through a Polars type-casting and quality-flagging pipeline in memory, and upserts them idempotently into a local DuckDB database. The command prints a plain-text summary of records fetched, stored, and flagged. No intermediate files touch disk; all processing happens in-memory via Polars lazy frames.

## Technical Context

**Language/Version**: Python 3.11+, packaged with `pyproject.toml`, CLI entrypoint `pipeline` under `[project.scripts]`
**Primary Dependencies**: httpx (sync client for SODA API), polars (lazy frames for data processing), duckdb (local analytical database), python-dotenv (`.env` config loading)
**Storage**: DuckDB local file, default `./data/iowa_liquor.duckdb`, configurable via `DUCKDB_PATH` env var
**Testing**: pytest with fixtures; golden-file integration test, unit tests per failure mode, idempotency test
**Target Platform**: Linux, macOS, Windows (CLI)
**Project Type**: CLI application
**Performance Goals**: Ingest a full year (~300k–400k rows) within a reasonable time; pagination at 50,000 rows per API page
**Constraints**: No intermediate files on disk; all in-memory via Polars. No orchestration frameworks. Plain argparse CLI. No sodapy or requests.
**Scale/Scope**: Single-user local tool, one year of data per invocation (~300k–400k rows)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle                      | Status | Evidence                                                                                                                                                                                                     |
| ------------------------------ | ------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| I. Code Quality                | ✅ PASS | Single-responsibility modules: `soda_client.py` (HTTP), `transform.py` (Polars), `db.py` (DuckDB), `cli.py` (argparse). No magic numbers — constants for page size, API URL. Config externalized via `.env`. |
| II. Testing Standards          | ✅ PASS | Golden-file integration test with 10-row fixture, unit tests per failure mode, idempotency test. Test data is deterministic and version-controlled.                                                          |
| III. Data Pipeline Reliability | ✅ PASS | Idempotent via year-scoped DELETE + INSERT in a single transaction. Quality rows flagged, not dropped. No silent data loss. Config externalized.                                                             |
| IV. CLI Usability              | ✅ PASS | `--help` documentation. Errors to stderr with actionable messages. Normal output to stdout. Non-zero exit codes on failure.                                                                                  |
| V. Correctness Requirements    | ✅ PASS | Column types validated after casting. Row counts preserved (quality rows flagged, not dropped). Idempotency verified by test.                                                                                |

**Gate result**: PASS — no violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-liquor-sales-ingest/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── soda-api.md      # SODA query contract
│   ├── cli-output.md    # CLI output contract
│   └── error-codes.md   # Failure modes & exit codes
└── tasks.md             # Phase 2 output (created by /speckit.tasks)
```

### Source Code (repository root)

```text
src/
└── pipeline/
    ├── __init__.py
    ├── __main__.py      # python -m pipeline support
    ├── cli.py           # argparse CLI, entrypoint
    ├── soda_client.py   # httpx SODA API client with pagination
    ├── transform.py     # Polars type-casting & quality flagging
    └── db.py            # DuckDB schema, upsert, connection management

tests/
├── fixtures/
│   └── soda_2020_10rows.json   # Golden-file fixture
├── test_ingest_integration.py  # End-to-end golden-file test
├── test_soda_client.py         # Unit tests for API client & failure modes
├── test_transform.py           # Unit tests for Polars pipeline
├── test_db.py                  # Unit tests for DuckDB operations
└── test_idempotency.py         # Idempotency assertion test

pyproject.toml
.env.example
```

**Structure Decision**: Single-project flat layout under `src/pipeline/` with domain-separated modules. Tests mirror source structure at the top level.

## Complexity Tracking

No constitution violations — table not needed.
