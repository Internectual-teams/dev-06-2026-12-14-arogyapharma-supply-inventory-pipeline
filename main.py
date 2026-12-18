"""ArogyaPharma integrated inventory pipeline."""

import os

from inventory_service.inventory_manager import process_inventory_logs
from eda_pipeline.data_cleaning import (
    export_cleaned_inventory,
    generate_inventory_summary
)
from sql_analytics.main import run_sql_analytics


def run_pipeline(
    input_path="data/inventory_logs.json",
    cleaned_path="cleaned_inventory.csv",
    database_path="inventory.db"
):
    """Execute the complete inventory data pipeline."""

    print("\n=== ArogyaPharma Inventory Pipeline ===")

    # Step 1: Process inventory data
    print("\n1. Processing inventory records...")

    inventory = process_inventory_logs(input_path)

    print(f"Valid inventory records: {len(inventory)}")

    # Step 2: Clean and export inventory
    print("\n2. Running EDA and data cleaning...")

    cleaned_file = export_cleaned_inventory(
        inventory, cleaned_path
    )

    summary = generate_inventory_summary(inventory)

    print("EDA summary:", summary)

    # Step 3: Run SQL analytics
    print("\n3. Running SQL analytics...")

    analytics = run_sql_analytics(
        cleaned_file, database_path
    )

    print("\n=== Pipeline Completed Successfully ===")

    return {
        "inventory_records": len(inventory),
        "cleaned_file": cleaned_file,
        "eda_summary": summary,
        "sql_analytics": analytics
    }


if __name__ == "__main__":
    run_pipeline()