# Quickstart: Iowa Liquor Sales Ingest

Get from zero to querying Iowa Liquor Sales data in under 5 minutes.

## Prerequisites

- Python 3.11 or later
- Internet connection (for fetching data from the Iowa Data Portal)

## 1. Clone and install

```bash
git clone <repo-url>
cd speckit-workshop-datascience-demo
pip install -e .
```

This installs the `pipeline` CLI command.

## 2. (Optional) Configure environment

Create a `.env` file in the project root:

```bash
cp .env.example .env
```

Edit `.env` to set:

```
# Optional: raises SODA API rate limit ceiling
SODA_APP_TOKEN=your_token_here

# Optional: custom database path (default: ./data/iowa_liquor.duckdb)
DUCKDB_PATH=./data/iowa_liquor.duckdb
```

## 3. Ingest a year of data

```bash
pipeline ingest --year 2020
```

You'll see page-by-page progress, then a summary:

```
Fetching Iowa Liquor Sales for 2020...
  Page 1: 50000 records
  Page 2: 50000 records
  ...
Ingestion complete for 2020.
  Records fetched:  312345
  Records stored:   312345
  Quality issues:   17
```

## 4. Query the data

Connect to the database with any DuckDB-compatible tool:

```bash
duckdb ./data/iowa_liquor.duckdb
```

```sql
SELECT county, SUM(sale_dollars) as total_sales
FROM sales
WHERE year(date) = 2020
GROUP BY county
ORDER BY total_sales DESC
LIMIT 10;
```

## 5. Re-run safely

The ingest is idempotent. Running the same year again replaces the data without creating duplicates:

```bash
pipeline ingest --year 2020  # safe to re-run
```

## Alternative: run without installing

```bash
python -m pipeline ingest --year 2020
```

## Troubleshooting

| Problem                                     | Solution                       |
| ------------------------------------------- | ------------------------------ |
| `Error: Could not connect to data.iowa.gov` | Check your internet connection |
| `Error: SODA API rate limit exceeded`       | Set `SODA_APP_TOKEN` in `.env` |
| `Error: Invalid year`                       | Use a 4-digit year like `2020` |
| `Error: Year NNNN is in the future`         | Use a year ≤ current year      |
