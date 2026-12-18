"""SQL Analytics package for ArogyaPharma Supply & Inventory Pipeline."""

from sql_analytics.db_schema import (
    EXPECTED_COLUMNS,
    EXPECTED_SCHEMA,
    INVENTORY_TABLE_NAME,
    create_inventory_table,
    get_table_schema,
    verify_table_schema,
)

__all__ = [
    "CategoryAnalyticsError",
    "EXPECTED_COLUMNS",
    "EXPECTED_SCHEMA",
    "INVENTORY_TABLE_NAME",
    "InventoryIngestionError",
    "create_inventory_table",
    "execute_named_query",
    "explain_window_query_plan",
    "format_tabular_report",
    "get_table_schema",
    "ingest_csv_to_sqlite",
    "load_and_validate_csv",
    "load_queries",
    "run_above_average_categories",
    "run_category_stock_ranking",
    "run_expiry_cohort_retention",
    "run_expiry_running_totals",
    "run_inventory_lifecycle_funnel",
    "run_partitioned_stock_distribution",
    "run_restocking_action_funnel",
    "verify_table_schema",
]


def __getattr__(name: str):
    if name in {
        "InventoryIngestionError",
        "ingest_csv_to_sqlite",
        "load_and_validate_csv",
    }:
        from sql_analytics import ingest_inventory

        return getattr(ingest_inventory, name)
    if name in {
        "CategoryAnalyticsError",
        "execute_named_query",
        "load_queries",
        "run_above_average_categories",
        "run_category_stock_ranking",
    }:
        from sql_analytics import category_analytics

        return getattr(category_analytics, name)
    if name in {
        "explain_window_query_plan",
        "run_expiry_running_totals",
        "run_partitioned_stock_distribution",
    }:
        from sql_analytics import window_analytics

        return getattr(window_analytics, name)
    if name in {
        "format_tabular_report",
        "run_expiry_cohort_retention",
        "run_inventory_lifecycle_funnel",
        "run_restocking_action_funnel",
    }:
        from sql_analytics import lifecycle_analytics

        return getattr(lifecycle_analytics, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
