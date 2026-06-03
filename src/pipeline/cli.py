"""CLI entrypoint for the Iowa Liquor Sales pipeline."""

from __future__ import annotations

import argparse
import datetime
import sys


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pipeline",
        description="Iowa Liquor Sales ingestion pipeline",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # ingest subcommand
    ingest_parser = subparsers.add_parser(
        "ingest",
        help="Ingest a year of Iowa Liquor Sales data into DuckDB",
    )
    ingest_parser.add_argument(
        "--year",
        required=True,
        help="4-digit calendar year to ingest (e.g., 2024)",
    )

    # list-years subcommand
    subparsers.add_parser(
        "list-years",
        help="List all years currently stored in the database",
    )

    # insights subcommand
    insights_parser = subparsers.add_parser(
        "insights",
        help="Generate insights report and charts for a year of data",
    )
    insights_parser.add_argument(
        "--year",
        required=True,
        help="4-digit calendar year to analyse (e.g., 2024)",
    )

    # drop-year subcommand
    drop_parser = subparsers.add_parser(
        "drop-year",
        help="Remove all data for a specific year from the database",
    )
    drop_parser.add_argument(
        "--year",
        required=True,
        help="4-digit calendar year to drop (e.g., 2024)",
    )

    return parser


def _validate_year(raw: str) -> int:
    """Validate and return a 4-digit year, or exit with code 2."""
    try:
        year = int(raw)
    except ValueError:
        print(
            f"Error: Invalid year '{raw}'. Expected a 4-digit year (e.g., 2024).",
            file=sys.stderr,
        )
        sys.exit(2)

    if year < 1000 or year > 9999:
        print(
            f"Error: Invalid year '{raw}'. Expected a 4-digit year (e.g., 2024).",
            file=sys.stderr,
        )
        sys.exit(2)

    current_year = datetime.date.today().year
    if year > current_year:
        print(
            f"Error: Year {year} is in the future. Cannot ingest data that does not exist yet.",
            file=sys.stderr,
        )
        sys.exit(2)

    return year


def _run_ingest(year: int) -> None:
    """Execute the ingest pipeline for a given year."""
    from pipeline.soda_client import (
        ConnectionFailed,
        MalformedResponse,
        RateLimitExceeded,
        fetch_year,
    )
    from pipeline.transform import transform
    from pipeline.db import ensure_schema, get_connection, upsert_year
    from pipeline.config import DUCKDB_PATH

    try:
        rows = fetch_year(year)
    except RateLimitExceeded:
        print(
            "Error: SODA API rate limit exceeded. Retried 3 times. Try again later or set SODA_APP_TOKEN.",
            file=sys.stderr,
        )
        sys.exit(3)
    except ConnectionFailed:
        print(
            "Error: Could not connect to data.iowa.gov. Check your internet connection.",
            file=sys.stderr,
        )
        sys.exit(4)
    except MalformedResponse:
        print(
            "Error: Received invalid JSON from SODA API. The response could not be parsed.",
            file=sys.stderr,
        )
        sys.exit(5)

    if len(rows) == 0:
        print(f"No records found for {year}.", file=sys.stderr)
        sys.exit(1)

    df, quality_count = transform(rows)

    try:
        conn = get_connection(DUCKDB_PATH)
        ensure_schema(conn)
        upsert_year(conn, year, df)
        conn.close()
    except Exception as exc:
        print(
            f"Error: Failed to write to database at '{DUCKDB_PATH}'. {exc}",
            file=sys.stderr,
        )
        sys.exit(6)

    print(f"Ingestion complete for {year}.")
    print(f"  Records fetched:  {len(rows)}")
    print(f"  Records stored:   {df.height}")
    print(f"  Quality issues:   {quality_count}")


def _run_insights(year: int) -> None:
    """Generate insights report and charts for a given year."""
    import json
    import os

    from pipeline.config import DUCKDB_PATH
    from pipeline.db import get_connection
    from pipeline.insights import generate_insights
    from pipeline.charts import generate_charts

    try:
        conn = get_connection(DUCKDB_PATH)
    except Exception as exc:
        print(
            f"Error: Failed to read from database at '{DUCKDB_PATH}'. {exc}",
            file=sys.stderr,
        )
        sys.exit(6)

    try:
        report = generate_insights(conn, year)
    except Exception as exc:
        conn.close()
        print(
            f"Error: Failed to read from database at '{DUCKDB_PATH}'. {exc}",
            file=sys.stderr,
        )
        sys.exit(6)

    if report["summary"]["total_rows"] == 0:
        conn.close()
        print(
            f"Error: no data for {year}. Run 'pipeline ingest --year {year}' first.",
            file=sys.stderr,
        )
        sys.exit(1)

    conn.close()

    json_path = f"output/insights_{year}.json"
    html_path = f"output/charts_{year}.html"

    try:
        os.makedirs("output", exist_ok=True)
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        generate_charts(
            report["monthly_trend"],
            report["top_sellers"],
            year,
            html_path,
        )
    except Exception as exc:
        print(
            f"Error: Failed to write output files. {exc}",
            file=sys.stderr,
        )
        sys.exit(7)

    total_revenue = report["summary"]["total_revenue"]
    top_item = (
        report["top_sellers"][0]["item_description"]
        if report["top_sellers"]
        else "(none)"
    )

    print(f"Insights generated for {year}.")
    print(f"  JSON report:   {json_path}")
    print(f"  HTML charts:   {html_path}")
    print(f"  Total rows:    {report['summary']['total_rows']}")
    print(f"  Total revenue: ${total_revenue:,.2f}")
    print(f"  Top item:      {top_item}")


def main(argv: list[str] | None = None) -> None:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        sys.exit(0)

    if args.command == "ingest":
        year = _validate_year(args.year)
        _run_ingest(year)
    elif args.command == "insights":
        year = _validate_year(args.year)
        _run_insights(year)
    elif args.command == "list-years":
        raise NotImplementedError("list-years command not yet implemented")
    elif args.command == "drop-year":
        raise NotImplementedError("drop-year command not yet implemented")
