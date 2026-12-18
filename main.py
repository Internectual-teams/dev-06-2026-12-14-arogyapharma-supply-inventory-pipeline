
"""SD-063-W2-02: Implement Modular Data Validation Pipeline.

Validates medicine inventory records and inventory sets.
"""

from datetime import datetime


REQUIRED_FIELDS = {
    "batch_id",
    "medicine_name",
    "category",
    "quantity",
    "expiry_date"
}


def validate_inventory_record(record):
    """Validate a single medicine inventory dictionary."""

    errors = []

    if not isinstance(record, dict):
        return False, ["Inventory record must be a dictionary"]

    missing_fields = REQUIRED_FIELDS - record.keys()
    extra_fields = record.keys() - REQUIRED_FIELDS

    if missing_fields:
        errors.append(
            f"Missing fields: {', '.join(sorted(missing_fields))}"
        )

    if extra_fields:
        errors.append(
            f"Unexpected fields: {', '.join(sorted(extra_fields))}"
        )

    for field in ("batch_id", "medicine_name", "category"):
        if field in record:
            value = record[field]

            if not isinstance(value, str) or not value.strip():
                errors.append(f"{field} must be a non-empty string")

    if "quantity" in record:
        quantity = record["quantity"]

        if isinstance(quantity, bool) or not isinstance(quantity, int):
            errors.append("Quantity must be an integer")
        elif quantity < 0:
            errors.append("Quantity cannot be negative")

    if "expiry_date" in record:
        expiry_date = record["expiry_date"]

        if not isinstance(expiry_date, str):
            errors.append("Expiry date must be a string")
        else:
            try:
                parsed_date = datetime.strptime(
                    expiry_date, "%Y-%m-%d"
                )

                if parsed_date.strftime("%Y-%m-%d") != expiry_date:
                    errors.append("Expiry date must use YYYY-MM-DD format")

            except ValueError:
                errors.append("Expiry date must be a valid YYYY-MM-DD date")

    return len(errors) == 0, errors


def validate_inventory_set(inventory_set):
    """Validate a set containing unique medicine batch IDs."""

    errors = []

    if not isinstance(inventory_set, (set, frozenset)):
        return False, ["Inventory IDs must be provided as a set"]

    for batch_id in inventory_set:
        if not isinstance(batch_id, str) or not batch_id.strip():
            errors.append("Every batch ID must be a non-empty string")

    return len(errors) == 0, errors


def validate_inventory_batch(records):
    """Validate multiple inventory records efficiently."""

    if not isinstance(records, (list, tuple)):
        return False, ["Inventory batch must be a list or tuple"]

    errors = []
    seen_batch_ids = set()

    for index, record in enumerate(records):
        is_valid, record_errors = validate_inventory_record(record)

        if not is_valid:
            for error in record_errors:
                errors.append(f"Record {index + 1}: {error}")
            continue

        batch_id = record["batch_id"]

        if batch_id in seen_batch_ids:
            errors.append(
                f"Record {index + 1}: Duplicate batch ID '{batch_id}'"
            )
        else:
            seen_batch_ids.add(batch_id)

    return len(errors) == 0, errors


def main():
    """Run a sample inventory validation."""

    sample_inventory = {
        "batch_id": "MED001",
        "medicine_name": "Paracetamol",
        "category": "Pain Relief",
        "quantity": 100,
        "expiry_date": "2027-12-31"
    }

    is_valid, errors = validate_inventory_record(sample_inventory)

    if is_valid:
        print("Inventory record is valid.")
    else:
        print("Inventory record is invalid.")
        for error in errors:
            print(error)

    inventory_ids = {"MED001", "MED002", "MED003"}

    is_valid, errors = validate_inventory_set(inventory_ids)

    print("Inventory set is valid." if is_valid else errors)


if __name__ == "__main__":
    main()
