
"""ArogyaPharma Mock API Interface."""

import json
import os
from datetime import datetime


DATA_FILE = "inventory_data.json"


def load_inventory():
    """Load inventory records from the local JSON file."""

    if not os.path.exists(DATA_FILE):
        return []

    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        if not isinstance(data, list):
            raise ValueError("Inventory JSON must contain a list")

        return data

    except (json.JSONDecodeError, OSError, ValueError) as error:
        raise ValueError(f"Unable to load inventory data: {error}")


def save_inventory(inventory):
    """Save inventory records to the local JSON file."""

    try:
        with open(DATA_FILE, "w", encoding="utf-8") as file:
            json.dump(inventory, file, indent=4)

        return True

    except (OSError, TypeError, ValueError):
        return False


def create_response(status_code, success, data=None, message=""):
    """Create a standardized mock API response."""

    return {
        "status_code": status_code,
        "success": success,
        "data": data,
        "message": message,
        "timestamp": datetime.now().isoformat()
    }


def mock_api_request(method, endpoint, payload=None):
    """Simulate API requests without using a live server."""

    if not isinstance(method, str) or not isinstance(endpoint, str):
        return create_response(
            400, False, message="Method and endpoint must be strings"
        )

    method = method.upper()
    endpoint = endpoint.strip()

    if not endpoint.startswith("/") or "?" in endpoint:
        return create_response(
            400, False, message="Invalid API endpoint"
        )

    allowed_methods = {"GET", "POST", "PUT", "DELETE"}

    if method not in allowed_methods:
        return create_response(
            405, False, message="Method not allowed"
        )

    if endpoint != "/inventory" and not endpoint.startswith("/inventory/"):
        return create_response(
            404, False, message="Endpoint not found"
        )

    try:
        inventory = load_inventory()
    except ValueError as error:
        return create_response(500, False, message=str(error))

    if endpoint == "/inventory":

        if method == "GET":
            return create_response(
                200, True, inventory, "Inventory retrieved successfully"
            )

        if method == "POST":
            if not isinstance(payload, dict):
                return create_response(
                    400, False, message="Request payload must be a dictionary"
                )

            batch_id = payload.get("batch_id")

            if not isinstance(batch_id, str) or not batch_id.strip():
                return create_response(
                    400, False, message="A valid batch_id is required"
                )

            if any(item.get("batch_id") == batch_id for item in inventory):
                return create_response(
                    409, False, message="Batch ID already exists"
                )

            inventory.append(payload.copy())

            if not save_inventory(inventory):
                return create_response(
                    500, False, message="Unable to save inventory"
                )

            return create_response(
                201, True, payload, "Inventory record created successfully"
            )

        return create_response(
            405, False, message="Method not allowed for this endpoint"
        )

    batch_id = endpoint[len("/inventory/"):]

    if not batch_id or "/" in batch_id:
        return create_response(
            400, False, message="Invalid batch ID"
        )

    record_index = next(
        (
            index for index, item in enumerate(inventory)
            if isinstance(item, dict) and item.get("batch_id") == batch_id
        ),
        None
    )

    if record_index is None:
        return create_response(
            404, False, message="Inventory record not found"
        )

    if method == "GET":
        return create_response(
            200, True, inventory[record_index],
            "Inventory record retrieved successfully"
        )

    if method == "PUT":
        if not isinstance(payload, dict):
            return create_response(
                400, False, message="Request payload must be a dictionary"
            )

        if payload.get("batch_id", batch_id) != batch_id:
            return create_response(
                400, False, message="Batch ID cannot be changed"
            )

        updated_record = inventory[record_index].copy()
        updated_record.update(payload)
        updated_record["batch_id"] = batch_id

        inventory[record_index] = updated_record

        if not save_inventory(inventory):
            return create_response(
                500, False, message="Unable to update inventory"
            )

        return create_response(
            200, True, updated_record, "Inventory updated successfully"
        )

    if method == "DELETE":
        deleted_record = inventory.pop(record_index)

        if not save_inventory(inventory):
            return create_response(
                500, False, message="Unable to delete inventory"
            )

        return create_response(
            200, True, deleted_record, "Inventory deleted successfully"
        )

    return create_response(
        405, False, message="Method not allowed"
    )


def main():
    """Demonstrate mock API operations."""

    response = mock_api_request("GET", "/inventory")

    print("Mock API Response:")
    print(json.dumps(response, indent=4))


if __name__ == "__main__":
    main()
