# SQL Analytics Module (`/sql_analytics`)

Local SQLite ingestion and analytics module for the **ArogyaPharma Supply & Inventory Pipeline** (Ticket `DA-0002-W4-01`).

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

## Running Tests

Using `unittest`:
```bash
python -m unittest discover -s sql_analytics/tests -v
```

Or with `pytest`:
```bash
pytest -p no:cacheprovider sql_analytics/tests -v
```
