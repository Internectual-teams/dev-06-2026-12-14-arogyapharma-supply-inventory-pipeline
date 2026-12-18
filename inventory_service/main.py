"""Inventory service entry point."""

import json

from inventory_service.inventory_manager import process_inventory_logs


def main(filepath="data/inventory_logs.json"):
    records = process_inventory_logs(filepath)

    print(f"Successfully processed {len(records)} inventory records.")

    return records


if __name__ == "__main__":
    result = main()
    print(json.dumps(result, indent=4))