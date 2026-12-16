"""Ingest cleaned_inventory.csv into a local SQLite database for SQL analytics."""

import argparse
import csv
from datetime import datetime
import logging
from pathlib import Path
import re
import sqlite3
import sys
from typing import Any, Sequence

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sql_analytics.db_schema import (
    EXPECTED_COLUMNS,
    INVENTORY_TABLE_NAME,
    create_inventory_table,
    verify_table_schema,
)

LOGGER = logging.getLogger(__name__)

DEFAULT_CSV_PATH = Path("cleaned_inventory.csv")
DEFAULT_DB_PATH = Path("sql_analytics/arogya_inventory.db")
VALID_MODES = ("replace", "append")
SUPPORTED_DATE_FORMATS = ("%Y-%m-%d", "%Y/%m/%d", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S")


class InventoryIngestionError(ValueError):
    """Raised when input CSV data or SQLite ingestion validation fails."""


def _require_non_empty_text(value: str | None, field_name: str, row_num: int) -> str:
    """Strip and validate a required text field."""
    if value is None or not value.strip():
        raise InventoryIngestionError(
            f"Row {row_num}: '{field_name}' must be a non-empty string."
        )
    return value.strip()


def _parse_non_negative_int(value: str | None, field_name: str, row_num: int) -> int:
    """Parse an ASCII integer field and ensure it is zero or positive."""
    text = _require_non_empty_text(value, field_name, row_num)
    if not re.fullmatch(r"[+-]?\d+", text, re.ASCII):
        raise InventoryIngestionError(
            f"Row {row_num}: '{field_name}' must be an integer, got {value!r}."
        )
    parsed = int(text)

    if parsed < 0:
        raise InventoryIngestionError(
            f"Row {row_num}: '{field_name}' cannot be negative, got {parsed}."
        )
    return parsed


def _parse_expiry_date(value: str | None, row_num: int) -> str:
    """Validate and normalize expiry_date to ISO-8601 YYYY-MM-DD format."""
    text = _require_non_empty_text(value, "expiry_date", row_num)
    for fmt in SUPPORTED_DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue

    raise InventoryIngestionError(
        f"Row {row_num}: 'expiry_date' has unsupported date format {value!r}; "
        "expected YYYY-MM-DD."
    )


def validate_headers(fieldnames: Sequence[str] | None) -> None:
    """Validate that CSV headers exist and include all required contract columns."""
    if not fieldnames:
        raise InventoryIngestionError("CSV file is empty or missing a header row.")

    cleaned = [name.strip() for name in fieldnames if name is not None]
    missing = [col for col in EXPECTED_COLUMNS if col not in cleaned]
    if missing:
        raise InventoryIngestionError(
            f"CSV is missing required column(s): {', '.join(missing)}. "
            f"Expected: {', '.join(EXPECTED_COLUMNS)}."
        )


def _validate_row(row: dict[str | None, Any], row_num: int) -> tuple[str, str, int, str, str]:
    """Validate and coerce a single CSV dictionary row to SQLite-ready types."""
    if None in row:
        raise InventoryIngestionError(
            f"Row {row_num}: contains unexpected extra columns not in the header."
        )

    product_id = _require_non_empty_text(row.get("product_id"), "product_id", row_num)
    category = _require_non_empty_text(row.get("category"), "category", row_num)
    stock_level = _parse_non_negative_int(row.get("stock_level"), "stock_level", row_num)
    expiry_date = _parse_expiry_date(row.get("expiry_date"), row_num)
    status = _require_non_empty_text(row.get("status"), "status", row_num)
    return (product_id, category, stock_level, expiry_date, status)


def load_and_validate_csv(
    csv_path: str | Path,
) -> list[tuple[str, str, int, str, str]]:
    """Read cleaned_inventory.csv and return validated tuples ready for insertion."""
    path = Path(csv_path)
    if not path.is_file():
        raise FileNotFoundError(f"Input CSV file not found: {path}")

    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        validate_headers(reader.fieldnames)
        # Normalize header keys in case surrounding whitespace exists.
        reader.fieldnames = [name.strip() for name in reader.fieldnames or ()]
        records = [
            _validate_row(row, row_num)
            for row_num, row in enumerate(reader, start=2)
        ]

    if not records:
        LOGGER.warning("CSV file '%s' contains headers but 0 data rows.", path)
    return records


def ingest_csv_to_sqlite(
    csv_path: str | Path,
    db_path: str | Path = DEFAULT_DB_PATH,
    mode: str = "replace",
) -> dict[str, Any]:
    """Ingest validated CSV inventory rows into a local SQLite database table.

    Args:
        csv_path: Path to cleaned_inventory.csv.
        db_path: Target SQLite database file path.
        mode: 'replace' rebuilds the inventory table; 'append' adds to existing rows.

    Returns:
        Summary dictionary with db_path, table_name, rows_ingested, and mode.
    """
    if mode not in VALID_MODES:
        raise ValueError(f"Unsupported mode {mode!r}; expected one of {VALID_MODES}.")

    # Validate CSV before opening or modifying the target database.
    records = load_and_validate_csv(csv_path)

    target_db = Path(db_path)
    target_db.parent.mkdir(parents=True, exist_ok=True)

    insert_sql = (
        f"INSERT INTO {INVENTORY_TABLE_NAME} "
        "(product_id, category, stock_level, expiry_date, status) "
        "VALUES (?, ?, ?, ?, ?);"
    )

    conn = sqlite3.connect(target_db)
    try:
        with conn:
            create_inventory_table(conn, replace=(mode == "replace"))
            if not verify_table_schema(conn, INVENTORY_TABLE_NAME):
                raise InventoryIngestionError(
                    f"Schema verification failed for table '{INVENTORY_TABLE_NAME}'."
                )
            conn.executemany(insert_sql, records)
    except sqlite3.Error as exc:
        raise InventoryIngestionError(f"SQLite ingestion failed: {exc}") from exc
    finally:
        conn.close()

    LOGGER.info(
        "Ingested %d record(s) from '%s' into '%s' (table=%s, mode=%s).",
        len(records),
        csv_path,
        target_db,
        INVENTORY_TABLE_NAME,
        mode,
    )
    return {
        "db_path": str(target_db),
        "table_name": INVENTORY_TABLE_NAME,
        "rows_ingested": len(records),
        "mode": mode,
    }


def build_arg_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser for inventory CSV ingestion."""
    parser = argparse.ArgumentParser(
        description="Ingest cleaned_inventory.csv into a local SQLite database."
    )
    parser.add_argument(
        "--csv",
        type=Path,
        default=DEFAULT_CSV_PATH,
        help="Path to input CSV file (default: cleaned_inventory.csv).",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="Path to output SQLite DB (default: sql_analytics/arogya_inventory.db).",
    )
    parser.add_argument(
        "--mode",
        choices=VALID_MODES,
        default="replace",
        help="Table write mode: 'replace' (default) or 'append'.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint for ingesting inventory CSV data into SQLite."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    args = build_arg_parser().parse_args(argv)
    try:
        summary = ingest_csv_to_sqlite(csv_path=args.csv, db_path=args.db, mode=args.mode)
    except (FileNotFoundError, InventoryIngestionError, ValueError) as exc:
        LOGGER.error("%s", exc)
        return 1

    print(
        f"Loaded {summary['rows_ingested']} row(s) into "
        f"{summary['db_path']} ({summary['table_name']})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
