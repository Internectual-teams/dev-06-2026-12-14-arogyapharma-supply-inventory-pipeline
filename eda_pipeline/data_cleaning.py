"""Clean inventory data and export it to CSV."""

import csv
import os
from datetime import datetime


REQUIRED_COLUMNS = [
    "product_id",
    "category",
    "stock_level",
    "expiry_date",
    "status"
]


def clean_inventory_data(records):
    """Remove invalid and duplicate inventory records."""

    if not isinstance(records, list):
        raise ValueError("Records must be provided as a list")

    cleaned = []
    seen_ids = set()

    for record in records:
        if not isinstance(record, dict):
            continue

        if not all(key in record for key in REQUIRED_COLUMNS):
            continue

        product_id = record["product_id"]
        category = record["category"]
        stock = record["stock_level"]
        expiry = record["expiry_date"]
        status = record["status"]

        if not isinstance(product_id, str) or not product_id.strip():
            continue

        if not isinstance(category, str) or not category.strip():
            continue

        if isinstance(stock, bool) or not isinstance(stock, int) or stock < 0:
            continue

        try:
            datetime.strptime(expiry, "%Y-%m-%d")
        except (ValueError, TypeError):
            continue

        if status not in (
            "available", "low_stock", "out_of_stock", "expired"
        ):
            continue

        if product_id in seen_ids:
            continue

        seen_ids.add(product_id)

        cleaned.append({
            "product_id": product_id.strip(),
            "category": category.strip(),
            "stock_level": stock,
            "expiry_date": expiry,
            "status": status
        })

    return cleaned


def export_cleaned_inventory(records, output_path="cleaned_inventory.csv"):
    """Export cleaned records to a CSV file."""

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    cleaned = clean_inventory_data(records)

    with open(output_path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=REQUIRED_COLUMNS)
        writer.writeheader()
        writer.writerows(cleaned)

    return output_path


def generate_inventory_summary(records):
    """Generate basic inventory statistics."""

    total_records = len(records)
    total_stock = sum(record["stock_level"] for record in records)

    category_counts = {}

    for record in records:
        category = record["category"]
        category_counts[category] = category_counts.get(category, 0) + 1

    return {
        "total_records": total_records,
        "total_stock": total_stock,
        "category_counts": category_counts
    }