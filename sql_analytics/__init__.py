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
    "get_table_schema",
    "ingest_csv_to_sqlite",
    "load_and_validate_csv",
    "load_queries",
    "run_above_average_categories",
    "run_category_stock_ranking",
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
        "load_queries",
        "run_above_average_categories",
        "run_category_stock_ranking",
    }:
        from sql_analytics import category_analytics

        return getattr(category_analytics, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
