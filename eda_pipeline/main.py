"""EDA pipeline entry point."""

from inventory_service.inventory_manager import process_inventory_logs

from eda_pipeline.data_cleaning import (
    export_cleaned_inventory,
    generate_inventory_summary
)


def main(input_path="data/inventory_logs.json",
         output_path="cleaned_inventory.csv"):

    records = process_inventory_logs(input_path)

    output_file = export_cleaned_inventory(records, output_path)

    summary = generate_inventory_summary(records)

    print("EDA pipeline completed.")
    print("Cleaned file:", output_file)
    print("Summary:", summary)

    return summary


if __name__ == "__main__":
    main()