# Data Model: Iowa Liquor Sales Ingest

**Feature**: `001-liquor-sales-ingest` | **Date**: 2026-06-02

## Entities

### Sales Record

A single liquor sale transaction from the Iowa Data Portal SODA API, stored in the local DuckDB database.

### DuckDB Schema DDL

```sql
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
```

### Column Descriptions

| Column                | SQL Type             | Source                | Notes                                                                                                |
| --------------------- | -------------------- | --------------------- | ---------------------------------------------------------------------------------------------------- |
| `invoice_line_no`     | `VARCHAR NOT NULL`   | `invoice_line_no`     | Primary business key. Format: `INV-NNNNNNNNNNN`. UNIQUE constraint enforces idempotency at DB level. |
| `date`                | `TIMESTAMP NOT NULL` | `date`                | Sale date. Cast from ISO string `YYYY-MM-DDT00:00:00.000`. Used for year-scoped DELETE.              |
| `store`               | `VARCHAR`            | `store`               | Store number. Kept as string (leading zeros possible).                                               |
| `name`                | `VARCHAR`            | `name`                | Store name.                                                                                          |
| `address`             | `VARCHAR`            | `address`             | Store street address.                                                                                |
| `city`                | `VARCHAR`            | `city`                | Store city.                                                                                          |
| `zipcode`             | `VARCHAR`            | `zipcode`             | Store ZIP code. Kept as string (leading zeros).                                                      |
| `county_number`       | `VARCHAR`            | `county_number`       | County FIPS code. Kept as string.                                                                    |
| `county`              | `VARCHAR`            | `county`              | County name.                                                                                         |
| `category`            | `VARCHAR`            | `category`            | Liquor category code.                                                                                |
| `category_name`       | `VARCHAR`            | `category_name`       | Liquor category description.                                                                         |
| `vendor_no`           | `VARCHAR`            | `vendor_no`           | Vendor number.                                                                                       |
| `vendor_name`         | `VARCHAR`            | `vendor_name`         | Vendor name.                                                                                         |
| `itemno`              | `VARCHAR`            | `itemno`              | Item number / SKU.                                                                                   |
| `im_desc`             | `VARCHAR`            | `im_desc`             | Item description.                                                                                    |
| `pack`                | `INTEGER`            | `pack`                | Number of bottles per pack. Cast from string.                                                        |
| `bottle_volume_ml`    | `INTEGER`            | `bottle_volume_ml`    | Bottle volume in milliliters. Cast from string.                                                      |
| `state_bottle_cost`   | `DOUBLE`             | `state_bottle_cost`   | State cost per bottle in USD. Cast from string.                                                      |
| `state_bottle_retail` | `DOUBLE`             | `state_bottle_retail` | State retail price per bottle in USD. Cast from string.                                              |
| `sale_bottles`        | `INTEGER`            | `sale_bottles`        | Number of bottles sold. Cast from string.                                                            |
| `sale_dollars`        | `DOUBLE`             | `sale_dollars`        | Total sale amount in USD. Cast from string. **Quality flag trigger**: null or ≤ 0.                   |
| `sale_liters`         | `DOUBLE`             | `sale_liters`         | Volume sold in liters. Cast from string.                                                             |
| `sale_gallons`        | `DOUBLE`             | `sale_gallons`        | Volume sold in gallons. Cast from string.                                                            |
| `_quality_flag`       | `BOOLEAN NOT NULL`   | computed              | `True` when `sale_dollars` is null or ≤ 0. Default `False`.                                          |

### Constraints

- **UNIQUE(`invoice_line_no`)**: Prevents duplicate rows at the database level. Acts as a safety net for the DELETE+INSERT idempotency strategy.
- **NOT NULL(`invoice_line_no`, `date`)**: Essential columns for business key and year partitioning.
- **NOT NULL(`_quality_flag`)**: Always computed; defaults to `False`.

### Relationships

None — single-table design for v1. The `sales` table is the only entity.

### Upsert Strategy

```
BEGIN TRANSACTION;
  DELETE FROM sales WHERE year(date) = <YEAR>;
  INSERT INTO sales SELECT * FROM polars_dataframe;
COMMIT;
```

This is safe because the full year is fetched from the API before the DELETE executes. On any error, the transaction rolls back and no data is lost.

### Polars-to-DuckDB Type Mapping

| Polars Type | DuckDB Type |
| ----------- | ----------- |
| `Utf8`      | `VARCHAR`   |
| `Datetime`  | `TIMESTAMP` |
| `Int32`     | `INTEGER`   |
| `Float64`   | `DOUBLE`    |
| `Boolean`   | `BOOLEAN`   |
