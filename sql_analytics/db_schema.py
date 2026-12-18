"""SQLite schema definition and verification helpers for inventory analytics."""

import sqlite3
from typing import Any

INVENTORY_TABLE_NAME = "inventory"

EXPECTED_COLUMNS: tuple[str, ...] = (
    "product_id",
    "category",
    "stock_level",
    "expiry_date",
    "status",
)

EXPECTED_SCHEMA: dict[str, str] = {
    "id": "INTEGER",
    "product_id": "TEXT",
    "category": "TEXT",
    "stock_level": "INTEGER",
    "expiry_date": "TEXT",
    "status": "TEXT",
}

CREATE_INVENTORY_TABLE_SQL = f"""
CREATE TABLE IF NOT EXISTS {INVENTORY_TABLE_NAME} (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id TEXT NOT NULL,
    category TEXT NOT NULL,
    stock_level INTEGER NOT NULL CHECK (stock_level >= 0),
    expiry_date TEXT NOT NULL,
    status TEXT NOT NULL
);
"""

CREATE_PRODUCT_INDEX_SQL = f"""
CREATE INDEX IF NOT EXISTS idx_{INVENTORY_TABLE_NAME}_product_id
ON {INVENTORY_TABLE_NAME} (product_id);
"""

CREATE_CATEGORY_INDEX_SQL = f"""
CREATE INDEX IF NOT EXISTS idx_{INVENTORY_TABLE_NAME}_category
ON {INVENTORY_TABLE_NAME} (category);
"""

CREATE_CATEGORY_STOCK_INDEX_SQL = f"""
CREATE INDEX IF NOT EXISTS idx_{INVENTORY_TABLE_NAME}_category_stock
ON {INVENTORY_TABLE_NAME} (category ASC, stock_level DESC, id ASC);
"""

CREATE_CATEGORY_EXPIRY_INDEX_SQL = f"""
CREATE INDEX IF NOT EXISTS idx_{INVENTORY_TABLE_NAME}_category_expiry
ON {INVENTORY_TABLE_NAME} (category ASC, expiry_date ASC, id ASC);
"""


def create_inventory_table(conn: sqlite3.Connection, replace: bool = False) -> None:
    """Create the inventory table and indexes in the connected SQLite database.

    When replace is True, any existing inventory table is dropped first so the
    schema and rows are rebuilt cleanly.
    """
    if replace:
        conn.execute(f"DROP TABLE IF EXISTS {INVENTORY_TABLE_NAME};")
    conn.execute(CREATE_INVENTORY_TABLE_SQL)
    if not verify_table_schema(conn, INVENTORY_TABLE_NAME):
        raise sqlite3.DatabaseError(
            f"Schema verification failed for table '{INVENTORY_TABLE_NAME}'."
        )
    conn.execute(CREATE_PRODUCT_INDEX_SQL)
    conn.execute(CREATE_CATEGORY_INDEX_SQL)
    conn.execute(CREATE_CATEGORY_STOCK_INDEX_SQL)
    conn.execute(CREATE_CATEGORY_EXPIRY_INDEX_SQL)


def get_table_schema(
    conn: sqlite3.Connection,
    table_name: str = INVENTORY_TABLE_NAME,
) -> list[dict[str, Any]]:
    """Return column metadata from PRAGMA table_info for the given table."""
    if not table_name.isidentifier():
        raise ValueError(f"Invalid SQLite table name: {table_name!r}")

    cursor = conn.execute(f"PRAGMA table_info({table_name});")
    rows = cursor.fetchall()
    return [
        {
            "cid": row[0],
            "name": row[1],
            "type": row[2],
            "notnull": bool(row[3]),
            "default_value": row[4],
            "pk": bool(row[5]),
        }
        for row in rows
    ]


def verify_table_schema(
    conn: sqlite3.Connection,
    table_name: str = INVENTORY_TABLE_NAME,
) -> bool:
    """Verify that the target table exists and matches EXPECTED_SCHEMA types."""
    columns = get_table_schema(conn, table_name=table_name)
    if not columns:
        return False

    actual_schema = {col["name"]: col["type"].upper() for col in columns}
    return actual_schema == EXPECTED_SCHEMA
