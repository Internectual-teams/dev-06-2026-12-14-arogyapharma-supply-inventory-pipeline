"""Execute CTE and subquery SQL analytics to rank medicine categories by stock volume."""

import argparse
import json
import logging
from pathlib import Path
import sqlite3
import sys
from typing import Any, Sequence

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sql_analytics.db_schema import INVENTORY_TABLE_NAME, verify_table_schema

LOGGER = logging.getLogger(__name__)

DEFAULT_DB_PATH = Path("sql_analytics/arogya_inventory.db")
DEFAULT_SQL_PATH = Path(__file__).with_name("category_stock_queries.sql")
QUERY_MARKER = "-- name:"


class CategoryAnalyticsError(RuntimeError):
    """Raised when SQL analytics queries cannot be loaded or executed."""


def load_queries(sql_path: str | Path = DEFAULT_SQL_PATH) -> dict[str, str]:
    """Parse named SQL query blocks from a .sql file."""
    path = Path(sql_path)
    if not path.is_file():
        raise FileNotFoundError(f"SQL query file not found: {path}")

    queries: dict[str, list[str]] = {}
    current_name: str | None = None

    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith(QUERY_MARKER):
            name = stripped[len(QUERY_MARKER) :].strip()
            if not name:
                raise CategoryAnalyticsError(f"Found empty query marker in '{path}'.")
            if name in queries:
                raise CategoryAnalyticsError(
                    f"Duplicate query name {name!r} in '{path}'."
                )
            current_name = name
            queries[current_name] = []
        elif current_name is not None:
            queries[current_name].append(line)

    parsed = {
        name: "\n".join(lines).strip()
        for name, lines in queries.items()
        if "\n".join(lines).strip()
    }
    if not parsed:
        raise CategoryAnalyticsError(f"No named SQL queries found in '{path}'.")
    return parsed


def execute_named_query(
    db_source: str | Path | sqlite3.Connection,
    query_name: str,
    sql_path: str | Path = DEFAULT_SQL_PATH,
    explain: bool = False,
    params: dict[str, Any] | Sequence[Any] = (),
) -> list[dict[str, Any]]:
    """Run a named analytics query (or its query plan) against SQLite."""
    queries = load_queries(sql_path=sql_path)
    if query_name not in queries:
        raise CategoryAnalyticsError(
            f"Query {query_name!r} not found in '{sql_path}'."
        )

    sql_text = f"EXPLAIN QUERY PLAN {queries[query_name]}" if explain else queries[query_name]
    owns_connection = not isinstance(db_source, sqlite3.Connection)

    if owns_connection:
        db_path = Path(db_source)
        if not db_path.is_file():
            raise FileNotFoundError(f"SQLite database file not found: {db_path}")
        conn = sqlite3.connect(db_path)
    else:
        conn = db_source

    previous_factory = conn.row_factory
    try:
        if not verify_table_schema(conn, INVENTORY_TABLE_NAME):
            raise CategoryAnalyticsError(
                f"Table '{INVENTORY_TABLE_NAME}' is missing or has an invalid schema."
            )
        conn.row_factory = sqlite3.Row
        rows = conn.execute(sql_text, params).fetchall()
        return [dict(row) for row in rows]
    except sqlite3.Error as exc:
        raise CategoryAnalyticsError(f"Failed executing query {query_name!r}: {exc}") from exc
    finally:
        conn.row_factory = previous_factory
        if owns_connection:
            conn.close()


def run_category_stock_ranking(
    db_source: str | Path | sqlite3.Connection = DEFAULT_DB_PATH,
    sql_path: str | Path = DEFAULT_SQL_PATH,
) -> list[dict[str, Any]]:
    """Rank all medicine categories by total stock volume with conditional metrics."""
    return execute_named_query(
        db_source=db_source,
        query_name="rank_categories_by_stock_volume",
        sql_path=sql_path,
    )


def run_above_average_categories(
    db_source: str | Path | sqlite3.Connection = DEFAULT_DB_PATH,
    sql_path: str | Path = DEFAULT_SQL_PATH,
) -> list[dict[str, Any]]:
    """Return categories whose total stock exceeds the category-level average."""
    return execute_named_query(
        db_source=db_source,
        query_name="filter_above_average_categories",
        sql_path=sql_path,
    )


def build_arg_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser for category stock analytics."""
    parser = argparse.ArgumentParser(
        description="Run CTE and subquery SQL analytics on the local SQLite inventory DB."
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="Path to SQLite database (default: sql_analytics/arogya_inventory.db).",
    )
    parser.add_argument(
        "--query",
        choices=("ranking", "above-average"),
        default="ranking",
        help="Analytics query to run: 'ranking' (default) or 'above-average'.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint for running medicine category stock analytics."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    args = build_arg_parser().parse_args(argv)
    runner = (
        run_category_stock_ranking
        if args.query == "ranking"
        else run_above_average_categories
    )
    try:
        results = runner(db_source=args.db)
    except (FileNotFoundError, CategoryAnalyticsError) as exc:
        LOGGER.error("%s", exc)
        return 1

    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
