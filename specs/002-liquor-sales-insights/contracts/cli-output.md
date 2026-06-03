# Contract: CLI Output

**Feature**: `002-liquor-sales-insights` | **Date**: 2026-06-03

## Stdout — Success Output

After both files are generated, print the following to stdout:

```
Insights generated for {YEAR}.
  JSON report:   output/insights_{YEAR}.json
  HTML charts:   output/charts_{YEAR}.html
  Total rows:    {total_rows}
  Total revenue: ${total_revenue:,.2f}
  Top item:      {top_item_description}
```

### Field Formatting

- `{YEAR}`: 4-digit year as provided by the user
- `{total_rows}`: Integer, no thousands separator
- `{total_revenue}`: USD with dollar sign, comma thousands separator, 2 decimal places (e.g., `$1,221.07`)
- `{top_item_description}`: The `item_description` of the first entry in `top_sellers`. If `top_sellers` is empty, print `(none)`

### Example

```
Insights generated for 2020.
  JSON report:   output/insights_2020.json
  HTML charts:   output/charts_2020.html
  Total rows:    10
  Total revenue: $1,221.07
  Top item:      CROWN ROYAL
```

## Stderr — Error Output

All error messages go to stderr. See `error-codes.md` for the full list.

## Help Text

The `insights` subcommand should appear in `pipeline --help`:

```
Available commands:
  ingest      Ingest a year of Iowa Liquor Sales data into DuckDB
  insights    Generate insights report and charts for a year of data
  list-years  List all years currently stored in the database
  drop-year   Remove all data for a specific year from the database
```

The `pipeline insights --help` output:

```
usage: pipeline insights [-h] --year YEAR

options:
  -h, --help   show this help message and exit
  --year YEAR  4-digit calendar year to analyse (e.g., 2024)
```
