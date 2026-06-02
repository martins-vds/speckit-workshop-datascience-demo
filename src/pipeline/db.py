"""DuckDB operations: schema management, upsert, and connection."""

from __future__ import annotations

import duckdb
import polars as pl

_CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS sales (
    invoice_line_no      VARCHAR NOT NULL,
    date                 TIMESTAMP NOT NULL,
    store                VARCHAR,
    name                 VARCHAR,
    address              VARCHAR,
    city                 VARCHAR,
    zipcode              VARCHAR,
    county_number        VARCHAR,
    county               VARCHAR,
    category             VARCHAR,
    category_name        VARCHAR,
    vendor_no            VARCHAR,
    vendor_name          VARCHAR,
    itemno               VARCHAR,
    im_desc              VARCHAR,
    pack                 INTEGER,
    bottle_volume_ml     INTEGER,
    state_bottle_cost    DOUBLE,
    state_bottle_retail  DOUBLE,
    sale_bottles         INTEGER,
    sale_dollars         DOUBLE,
    sale_liters          DOUBLE,
    sale_gallons         DOUBLE,
    _quality_flag        BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE (invoice_line_no)
);
"""


def get_connection(path: str) -> duckdb.DuckDBPyConnection:
    """Open and return a DuckDB connection at the given path."""
    return duckdb.connect(path)


def ensure_schema(conn: duckdb.DuckDBPyConnection) -> None:
    """Create the sales table if it does not exist."""
    conn.execute(_CREATE_TABLE_SQL)


def upsert_year(
    conn: duckdb.DuckDBPyConnection, year: int, df: pl.DataFrame
) -> None:
    """Delete existing rows for the year, then insert new rows.

    Runs in a single transaction so failure rolls back cleanly.
    """
    conn.execute("BEGIN TRANSACTION")
    try:
        conn.execute(
            "DELETE FROM sales WHERE year(date) = ?", [year]
        )
        conn.execute(
            "INSERT INTO sales SELECT * FROM df"
        )
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
