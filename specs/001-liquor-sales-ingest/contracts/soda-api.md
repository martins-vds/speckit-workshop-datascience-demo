# Contract: SODA API Query

**Feature**: `001-liquor-sales-ingest` | **Date**: 2026-06-02

## Endpoint

```
GET https://data.iowa.gov/resource/m3tr-qhgy.json
```

## Request Headers

| Header        | Value                             | Required                             |
| ------------- | --------------------------------- | ------------------------------------ |
| `X-App-Token` | Value of `SODA_APP_TOKEN` env var | Optional (raises rate limit ceiling) |

## Query Parameters

### Year-scoped page request

| Parameter | Value                                                          | Notes                                                       |
| --------- | -------------------------------------------------------------- | ----------------------------------------------------------- |
| `$where`  | `date between 'YYYY-01-01T00:00:00' and 'YYYY-12-31T23:59:59'` | Year scope — ensures pagination is bounded to a single year |
| `$limit`  | `50000`                                                        | Maximum allowed by SODA v2.0 endpoints                      |
| `$offset` | `0`, `50000`, `100000`, ...                                    | Incremented by `$limit` each page                           |
| `$order`  | `invoice_line_no`                                              | Deterministic ordering for stable pagination                |

### Selected fields

The `$select` parameter is **not used** — all fields are returned by the API. Unwanted columns (`store_location`, `:@computed_region_*`) are dropped in the Polars transform step, not at the API level. This avoids fragility if the API adds or renames computed columns.

## Pagination Algorithm

```
offset = 0
all_rows = []

while True:
    response = GET /resource/m3tr-qhgy.json
        ?$where=date between '{year}-01-01T00:00:00' and '{year}-12-31T23:59:59'
        &$limit=50000
        &$offset={offset}
        &$order=invoice_line_no

    rows = response.json()

    if len(rows) == 0:
        break

    all_rows.extend(rows)

    if len(rows) < 50000:
        break  # last page

    offset += 50000

return all_rows
```

**Key invariant**: Pagination is always scoped to a single year via `$where`. A bare `$offset` across the full dataset is **banned** per the constitution.

## Response Format

JSON array of objects. Each object has string values for all fields. Example:

```json
{
  "invoice_line_no": "INV-42111200042",
  "date": "2021-11-17T00:00:00.000",
  "store": "4777",
  "name": "CASEY'S GENERAL STORE #3730 / PAULLINA",
  "address": "222 NORTH CLARK STREET",
  "city": "PAULLINA",
  "zipcode": "51046",
  "county_number": "71",
  "county": "O'BRIEN",
  "category": "1081600",
  "category_name": "WHISKEY LIQUEUR",
  "vendor_no": "421",
  "vendor_name": "SAZERAC COMPANY  INC",
  "itemno": "65013",
  "im_desc": "FIREBALL CINNAMON WHISKEY MINI SLEEVE",
  "pack": "12",
  "bottle_volume_ml": "50",
  "state_bottle_cost": "4.30",
  "state_bottle_retail": "6.45",
  "sale_bottles": "12",
  "sale_dollars": "77.40",
  "sale_liters": "0.60",
  "sale_gallons": "0.15"
}
```

## Rate Limiting

- **HTTP 429**: Retry up to 3 times with exponential backoff (2s, 4s, 8s).
- After 3 retries, abort with exit code 3 and error message.
