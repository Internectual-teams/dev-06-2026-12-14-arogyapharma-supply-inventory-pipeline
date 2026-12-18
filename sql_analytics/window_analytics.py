"""Execute SQL window-function analytics for running totals and partitioned rankings."""

import argparse
import json
import logging
from pathlib import Path
import sqlite3
import sys
from typing import Any, Sequence

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sql_analytics.category_analytics import (
    CategoryAnalyticsError,
    DEFAULT_DB_PATH,
    execute_named_query,
)

LOGGER = logging.getLogger(__name__)

DEFAULT_WINDOW_SQL_PATH = Path(__file__).with_name("window_stock_queries.sql")


def run_partitioned_stock_distribution(
    db_source: str | Path | sqlite3.Connection = DEFAULT_DB_PATH,
    sql_path: str | Path = DEFAULT_WINDOW_SQL_PATH,
) -> list[dict[str, Any]]:
    """Compute partitioned rankings and running stock totals per medicine category."""
    return execute_named_query(
        db_source=db_source,
        query_name="partitioned_stock_distribution",
        sql_path=sql_path,
    )


def run_expiry_running_totals(
    db_source: str | Path | sqlite3.Connection = DEFAULT_DB_PATH,
    sql_path: str | Path = DEFAULT_WINDOW_SQL_PATH,
) -> list[dict[str, Any]]:
    """Compute expiry-ordered running totals within categories and globally."""
    return execute_named_query(
        db_source=db_source,
        query_name="expiry_stock_running_totals",
        sql_path=sql_path,
    )


def explain_window_query_plan(
    db_source: str | Path | sqlite3.Connection = DEFAULT_DB_PATH,
    query_name: str = "partitioned_stock_distribution",
    sql_path: str | Path = DEFAULT_WINDOW_SQL_PATH,
) -> list[dict[str, Any]]:
    """Return SQLite EXPLAIN QUERY PLAN rows for a window-function query."""
    return execute_named_query(
        db_source=db_source,
        query_name=query_name,
        sql_path=sql_path,
        explain=True,
    )


def build_arg_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser for window-function stock analytics."""
    parser = argparse.ArgumentParser(
        description="Run SQL window-function analytics on the local SQLite inventory DB."
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="Path to SQLite database (default: sql_analytics/arogya_inventory.db).",
    )
    parser.add_argument(
        "--query",
        choices=("distribution", "expiry-trends"),
        default="distribution",
        help="Window query to run: 'distribution' (default) or 'expiry-trends'.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint for running SQL window-function stock analytics."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    args = build_arg_parser().parse_args(argv)
    runner = (
        run_partitioned_stock_distribution
        if args.query == "distribution"
        else run_expiry_running_totals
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
