
import csv
import json

from inventory_service.medicine_batch import MedicineBatch


class InventoryManager:
    def __init__(self):
        # Dictionary stores batches using batch ID as the key
        self.batches = {}

    def add_batch(self, batch):
        """Add a medicine batch to inventory."""

        if not isinstance(batch, MedicineBatch):
            raise TypeError("Only MedicineBatch objects can be added")

        if batch.batch_id in self.batches:
            raise ValueError("Batch ID already exists")

        self.batches[batch.batch_id] = batch

    def search_batch(self, batch_id):
        """Search for a medicine batch using its ID."""

        return self.batches.get(batch_id)

    def search_by_category(self, category):
        """Find all batches belonging to a category."""

        return [
            batch for batch in self.batches.values()
            if batch.category.lower() == category.lower()
        ]

    def sort_batches(self, sort_by="quantity", reverse=False):
        """Sort batches by quantity, expiry date or medicine name."""

        allowed_fields = ("quantity", "expiry_date", "medicine_name")

        if sort_by not in allowed_fields:
            raise ValueError("Invalid sorting field")

        return sorted(
            self.batches.values(),
            key=lambda batch: getattr(batch, sort_by),
            reverse=reverse
        )

    def get_all_batches(self):
        """Return all inventory records as dictionaries."""

        return [
            batch.to_dict()
            for batch in self.batches.values()
        ]

    def to_json(self):
        """Convert all inventory records into a JSON string."""

        return json.dumps(self.get_all_batches(), indent=4)


def process_inventory_logs(filepath):
    """
    Read inventory records from a CSV file,
    validate records and return valid records as JSON.
    """

    inventory = InventoryManager()
    errors = []

    required_columns = {
        "batch_id",
        "medicine_name",
        "category",
        "quantity",
        "expiry_date"
    }

    try:
        with open(filepath, "r", newline="", encoding="utf-8-sig") as file:

            reader = csv.DictReader(file, skipinitialspace=True)

            if not reader.fieldnames:
                raise ValueError("CSV file is empty or missing headers")

            reader.fieldnames = [
                name.strip() for name in reader.fieldnames
            ]

            if not required_columns.issubset(set(reader.fieldnames)):
                raise ValueError("CSV is missing required columns")

            for row_number, row in enumerate(reader, start=2):

                try:
                    batch = MedicineBatch(
                        batch_id=row["batch_id"],
                        medicine_name=row["medicine_name"],
                        category=row["category"],
                        quantity=int(row["quantity"]),
                        expiry_date=row["expiry_date"]
                    )

                    inventory.add_batch(batch)

                except (ValueError, TypeError, KeyError) as error:
                    errors.append({
                        "row": row_number,
                        "reason": str(error)
                    })

    except FileNotFoundError:
        raise FileNotFoundError(
            f"Inventory file not found: {filepath}"
        )

    if errors:
        print("Invalid inventory records:")
        print(json.dumps(errors, indent=4))

    return inventory.to_json()
