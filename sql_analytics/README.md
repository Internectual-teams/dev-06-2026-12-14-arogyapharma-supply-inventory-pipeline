# SQL Analytics Module (`/sql_analytics`)

Local SQLite ingestion and analytics module for the **ArogyaPharma Supply & Inventory Pipeline** (Tickets `DA-0002-W4-01`, `DA-0002-W4-02`, `DA-0002-W4-03`, `DA-0002-W4-04`).

## Expected Input Contract

Consumes `cleaned_inventory.csv` (or `data/sample_cleaned.csv`) with columns:

| Column | SQLite Type | Constraints |
|---|---|---|
| `id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` (generated) |
| `product_id` | `TEXT` | `NOT NULL` (indexed) |
| `category` | `TEXT` | `NOT NULL` (indexed) |
| `stock_level` | `INTEGER` | `NOT NULL`, `CHECK (stock_level >= 0)` |
| `expiry_date` | `TEXT` | `NOT NULL`, normalized to `YYYY-MM-DD` |
| `status` | `TEXT` | `NOT NULL` |

## Usage

Run from the repository root using Python 3 (stdlib only, no external server required):

```bash
python -m sql_analytics.ingest_inventory --csv cleaned_inventory.csv --db sql_analytics/arogya_inventory.db --mode replace
```

Or directly as a script:

```bash
python sql_analytics/ingest_inventory.py --csv cleaned_inventory.csv --db sql_analytics/arogya_inventory.db --mode replace
```

### CLI Options
- `--csv`: Path to input CSV file (default: `cleaned_inventory.csv`).
- `--db`: Path to SQLite database file (default: `sql_analytics/arogya_inventory.db`).
- `--mode`: `replace` (rebuilds `inventory` table, default) or `append`.

## Category Stock Analytics (`DA-0002-W4-02`)

SQL queries in `sql_analytics/category_stock_queries.sql` use CTEs (`WITH`) and conditional/scalar subqueries to rank medicine categories by stock volume:

```bash
python -m sql_analytics.category_analytics --db sql_analytics/arogya_inventory.db --query ranking
```

Or directly as a script:

```bash
python sql_analytics/category_analytics.py --db sql_analytics/arogya_inventory.db --query above-average
```

## Window-Function Stock Analytics (`DA-0002-W4-03`)

SQL queries in `sql_analytics/window_stock_queries.sql` compute partitioned rankings (`ROW_NUMBER()`, `RANK()`) and running totals (`SUM() OVER`) backed by composite indexes on `(category, stock_level DESC, id)` and `(category, expiry_date, id)`:

```bash
python -m sql_analytics.window_analytics --db sql_analytics/arogya_inventory.db --query distribution
```

Or directly as a script:

```bash
python sql_analytics/window_analytics.py --db sql_analytics/arogya_inventory.db --query expiry-trends
```

## Cohort & Lifecycle Funnel Analytics (`DA-0002-W4-04`)

SQL queries in `sql_analytics/lifecycle_queries.sql` compute monthly expiry cohort retention, a 4-stage lifecycle funnel with conversion/drop-off percentages, and category restocking priority metrics:

```bash
python -m sql_analytics.lifecycle_analytics --db sql_analytics/arogya_inventory.db --query funnel --reference-date 2026-12-18 --format table
```

Or directly as a script:

```bash
python sql_analytics/lifecycle_analytics.py --db sql_analytics/arogya_inventory.db --query cohort --reference-date 2026-12-18 --format json
```

## Running Tests

Using `unittest`:
```bash
python -m unittest discover -s sql_analytics/tests -v
```

Or with `pytest`:
```bash
pytest -p no:cacheprovider sql_analytics/tests -v
```
