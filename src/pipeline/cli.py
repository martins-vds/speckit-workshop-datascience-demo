"""CLI entrypoint for the Iowa Liquor Sales pipeline."""

from __future__ import annotations

import argparse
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


def main(argv: list[str] | None = None) -> None:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        sys.exit(0)

    if args.command == "ingest":
        raise NotImplementedError("ingest command not yet implemented")
    elif args.command == "list-years":
        raise NotImplementedError("list-years command not yet implemented")
    elif args.command == "drop-year":
        raise NotImplementedError("drop-year command not yet implemented")
