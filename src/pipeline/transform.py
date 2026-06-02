"""Polars transform pipeline: type casting and quality flagging."""

from __future__ import annotations

import polars as pl

# Columns to drop from the raw API response
_DROP_PREFIXES = (":@computed_region_",)
_DROP_EXACT = {"store_location"}

# Columns to cast to Int32
_INT_COLUMNS = ("pack", "bottle_volume_ml", "sale_bottles")

# Columns to cast to Float64
_FLOAT_COLUMNS = (
    "state_bottle_cost",
    "state_bottle_retail",
    "sale_dollars",
    "sale_liters",
    "sale_gallons",
)


def transform(rows: list[dict]) -> tuple[pl.DataFrame, int]:
    """Transform raw SODA API rows into a typed Polars DataFrame.

    Returns:
        A tuple of (DataFrame, quality_count) where quality_count is the
        number of rows with null or non-positive sale_dollars.
    """
    lf = pl.LazyFrame(rows)

    # Drop unwanted columns
    drop_cols = [
        col
        for col in lf.collect_schema().names()
        if col in _DROP_EXACT
        or any(col.startswith(prefix) for prefix in _DROP_PREFIXES)
    ]
    if drop_cols:
        lf = lf.drop(drop_cols)

    # Cast date column
    lf = lf.with_columns(
        pl.col("date")
        .str.to_datetime("%Y-%m-%dT%H:%M:%S%.f")
        .alias("date")
    )

    # Cast integer columns
    for col in _INT_COLUMNS:
        if col in lf.collect_schema().names():
            lf = lf.with_columns(pl.col(col).cast(pl.Int32))

    # Cast float columns
    for col in _FLOAT_COLUMNS:
        if col in lf.collect_schema().names():
            lf = lf.with_columns(pl.col(col).cast(pl.Float64))

    # Compute quality flag
    lf = lf.with_columns(
        (pl.col("sale_dollars").is_null() | (pl.col("sale_dollars") <= 0))
        .alias("_quality_flag")
    )

    df = lf.collect()
    quality_count = df.filter(pl.col("_quality_flag")).height

    return df, quality_count
