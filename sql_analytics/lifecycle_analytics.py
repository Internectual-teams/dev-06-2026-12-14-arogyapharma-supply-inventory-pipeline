"""Cohort retention and lifecycle/restocking funnel analytics for inventory data."""

import argparse
from datetime import date, datetime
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

DEFAULT_LIFECYCLE_SQL_PATH = Path(__file__).with_name("lifecycle_queries.sql")
DEFAULT_EXPIRY_WINDOW_DAYS = 30
DEFAULT_HEALTHY_STOCK_THRESHOLD = 50
DEFAULT_TARGET_STOCK_LEVEL = 100


def _normalize_reference_date(reference_date: str | date | None) -> str:
    """Validate and normalize reference_date to ISO-8601 YYYY-MM-DD."""
    if reference_date is None:
        return date.today().isoformat()
    if isinstance(reference_date, date) and not isinstance(reference_date, datetime):
        return reference_date.isoformat()
    if isinstance(reference_date, datetime):
        return reference_date.date().isoformat()
    try:
        return datetime.strptime(str(reference_date).strip(), "%Y-%m-%d").date().isoformat()
    except ValueError as exc:
        raise ValueError(
            f"Invalid reference_date {reference_date!r}; expected YYYY-MM-DD."
        ) from exc


def _validate_non_negative_param(value: int, name: str) -> int:
    """Ensure threshold parameters are non-negative integers (excluding booleans)."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"Parameter '{name}' must be a non-negative integer, got {value!r}.")
    return value


def run_expiry_cohort_retention(
    db_source: str | Path | sqlite3.Connection = DEFAULT_DB_PATH,
    reference_date: str | date | None = None,
    expiry_window_days: int = DEFAULT_EXPIRY_WINDOW_DAYS,
    sql_path: str | Path = DEFAULT_LIFECYCLE_SQL_PATH,
) -> list[dict[str, Any]]:
    """Evaluate monthly expiry cohorts and stock retention rates."""
    params = {
        "reference_date": _normalize_reference_date(reference_date),
        "expiry_window_days": _validate_non_negative_param(
            expiry_window_days, "expiry_window_days"
        ),
    }
    return execute_named_query(
        db_source=db_source,
        query_name="expiry_cohort_retention",
        sql_path=sql_path,
        params=params,
    )


def run_inventory_lifecycle_funnel(
    db_source: str | Path | sqlite3.Connection = DEFAULT_DB_PATH,
    reference_date: str | date | None = None,
    healthy_stock_threshold: int = DEFAULT_HEALTHY_STOCK_THRESHOLD,
    sql_path: str | Path = DEFAULT_LIFECYCLE_SQL_PATH,
) -> list[dict[str, Any]]:
    """Compute structured 4-stage lifecycle funnel conversion and drop-off metrics."""
    params = {
        "reference_date": _normalize_reference_date(reference_date),
        "healthy_stock_threshold": _validate_non_negative_param(
            healthy_stock_threshold, "healthy_stock_threshold"
        ),
    }
    return execute_named_query(
        db_source=db_source,
        query_name="inventory_lifecycle_funnel",
        sql_path=sql_path,
        params=params,
    )


def run_restocking_action_funnel(
    db_source: str | Path | sqlite3.Connection = DEFAULT_DB_PATH,
    reference_date: str | date | None = None,
    expiry_window_days: int = DEFAULT_EXPIRY_WINDOW_DAYS,
    healthy_stock_threshold: int = DEFAULT_HEALTHY_STOCK_THRESHOLD,
    target_stock_level: int = DEFAULT_TARGET_STOCK_LEVEL,
    sql_path: str | Path = DEFAULT_LIFECYCLE_SQL_PATH,
) -> list[dict[str, Any]]:
    """Simulate category restocking demand across lifecycle drop-off stages."""
    params = {
        "reference_date": _normalize_reference_date(reference_date),
        "expiry_window_days": _validate_non_negative_param(
            expiry_window_days, "expiry_window_days"
        ),
        "healthy_stock_threshold": _validate_non_negative_param(
            healthy_stock_threshold, "healthy_stock_threshold"
        ),
        "target_stock_level": _validate_non_negative_param(
            target_stock_level, "target_stock_level"
        ),
    }
    return execute_named_query(
        db_source=db_source,
        query_name="restocking_action_funnel",
        sql_path=sql_path,
        params=params,
    )


def format_tabular_report(rows: Sequence[dict[str, Any]]) -> str:
    """Format query result rows into a clean fixed-width ASCII table."""
    if not rows:
        return "(no rows)"

    headers = list(rows[0].keys())
    widths = {
        header: max(len(header), *(len(str(row.get(header, ""))) for row in rows))
        for header in headers
    }
    header_line = " | ".join(header.ljust(widths[header]) for header in headers)
    separator = "-+-".join("-" * widths[header] for header in headers)
    body_lines = [
        " | ".join(str(row.get(header, "")).ljust(widths[header]) for header in headers)
        for row in rows
    ]
    return "\n".join([header_line, separator, *body_lines])


def build_arg_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser for cohort and funnel analytics."""
    parser = argparse.ArgumentParser(
        description="Run cohort retention and lifecycle funnel SQL analytics."
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=DEFAULT_DB_PATH,
        help="Path to SQLite database (default: sql_analytics/arogya_inventory.db).",
    )
    parser.add_argument(
        "--query",
        choices=("cohort", "funnel", "restock"),
        default="funnel",
        help="Analytics view: 'cohort', 'funnel' (default), or 'restock'.",
    )
    parser.add_argument(
        "--reference-date",
        default=None,
        help="Evaluation date in YYYY-MM-DD format (default: today).",
    )
    parser.add_argument(
        "--expiry-window-days",
        type=int,
        default=DEFAULT_EXPIRY_WINDOW_DAYS,
        help="Days ahead considered expiring soon (default: 30).",
    )
    parser.add_argument(
        "--healthy-threshold",
        type=int,
        default=DEFAULT_HEALTHY_STOCK_THRESHOLD,
        help="Minimum stock_level for healthy active stage (default: 50).",
    )
    parser.add_argument(
        "--target-stock",
        type=int,
        default=DEFAULT_TARGET_STOCK_LEVEL,
        help="Target stock level used to estimate restock units (default: 100).",
    )
    parser.add_argument(
        "--format",
        dest="output_format",
        choices=("table", "json"),
        default="table",
        help="Output format: 'table' (default) or 'json'.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entrypoint for cohort retention and lifecycle funnel analytics."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    args = build_arg_parser().parse_args(argv)
    try:
        if args.query == "cohort":
            results = run_expiry_cohort_retention(
                db_source=args.db,
                reference_date=args.reference_date,
                expiry_window_days=args.expiry_window_days,
            )
        elif args.query == "funnel":
            results = run_inventory_lifecycle_funnel(
                db_source=args.db,
                reference_date=args.reference_date,
                healthy_stock_threshold=args.healthy_threshold,
            )
        else:
            results = run_restocking_action_funnel(
                db_source=args.db,
                reference_date=args.reference_date,
                expiry_window_days=args.expiry_window_days,
                healthy_stock_threshold=args.healthy_threshold,
                target_stock_level=args.target_stock,
            )
    except (FileNotFoundError, CategoryAnalyticsError, ValueError) as exc:
        LOGGER.error("%s", exc)
        return 1

    if args.output_format == "json":
        print(json.dumps(results, indent=2))
    else:
        print(format_tabular_report(results))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
