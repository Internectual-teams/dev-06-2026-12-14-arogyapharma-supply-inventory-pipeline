
import csv
import json
import pytest

from inventory_service.medicine_batch import MedicineBatch
from inventory_service.inventory_manager import (
    InventoryManager,
    process_inventory_logs
)


def create_batch(
    batch_id="B001",
    medicine_name="Paracetamol",
    category="Painkiller",
    quantity=100,
    expiry_date="2027-12-31"
):
    return MedicineBatch(
        batch_id,
        medicine_name,
        category,
        quantity,
        expiry_date
    )


def test_create_valid_batch():
    batch = create_batch()

    assert batch.batch_id == "B001"
    assert batch.quantity == 100


def test_empty_batch_id():
    with pytest.raises(ValueError):
        create_batch(batch_id="")


def test_invalid_quantity():
    with pytest.raises(ValueError):
        create_batch(quantity=-10)


def test_boolean_quantity():
    with pytest.raises(ValueError):
        create_batch(quantity=True)


def test_invalid_expiry_date():
    with pytest.raises(ValueError):
        create_batch(expiry_date="31-12-2027")


def test_add_batch():
    manager = InventoryManager()
    batch = create_batch()

    manager.add_batch(batch)

    assert manager.search_batch("B001") == batch


def test_duplicate_batch():
    manager = InventoryManager()
    manager.add_batch(create_batch())

    with pytest.raises(ValueError):
        manager.add_batch(create_batch())


def test_invalid_batch_type():
    manager = InventoryManager()

    with pytest.raises(TypeError):
        manager.add_batch("invalid")


def test_search_missing_batch():
    manager = InventoryManager()

    assert manager.search_batch("B999") is None


def test_search_by_category():
    manager = InventoryManager()
    manager.add_batch(create_batch())
    manager.add_batch(
        create_batch(
            batch_id="B002",
            category="Antibiotic"
        )
    )

    result = manager.search_by_category("painkiller")

    assert len(result) == 1
    assert result[0].batch_id == "B001"


def test_sort_batches():
    manager = InventoryManager()
    manager.add_batch(create_batch(batch_id="B001", quantity=200))
    manager.add_batch(create_batch(batch_id="B002", quantity=50))

    result = manager.sort_batches()

    assert result[0].quantity == 50
    assert result[1].quantity == 200


def test_invalid_sort_field():
    manager = InventoryManager()

    with pytest.raises(ValueError):
        manager.sort_batches(sort_by="invalid")


def test_empty_inventory():
    manager = InventoryManager()

    assert manager.get_all_batches() == []
    assert manager.to_json() == "[]"


def test_process_inventory_logs(tmp_path):
    file_path = tmp_path / "inventory.csv"

    with open(file_path, "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow([
            "batch_id",
            "medicine_name",
            "category",
            "quantity",
            "expiry_date"
        ])
        writer.writerow([
            "B001",
            "Paracetamol",
            "Painkiller",
            "100",
            "2027-12-31"
        ])

    result = json.loads(process_inventory_logs(str(file_path)))

    assert len(result) == 1
    assert result[0]["batch_id"] == "B001"


def test_missing_inventory_file():
    with pytest.raises(FileNotFoundError):
        process_inventory_logs("missing_inventory.csv")
