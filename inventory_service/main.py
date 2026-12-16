
from inventory_service.medicine_batch import MedicineBatch
from inventory_service.inventory_manager import InventoryManager, process_inventory_logs


def main():
    inventory = InventoryManager()

    # Add sample medicine batches
    sample_batches = [
        MedicineBatch("B101", "Paracetamol", "Pain Relief", 500, "2027-06-15"),
        MedicineBatch("B102", "Cetirizine", "Allergy", 200, "2027-03-10"),
        MedicineBatch("B103", "Amoxicillin", "Antibiotic", 350, "2027-01-20"),
        MedicineBatch("B104", "Vitamin C", "Supplement", 150, "2027-09-10")
    ]

    for batch in sample_batches:
        inventory.add_batch(batch)

    # Display all medicine batches
    print("\nALL MEDICINE BATCHES")
    print(inventory.to_json())

    # Search by batch ID
    print("\nSEARCH BY BATCH ID")
    result = inventory.search_batch("B101")

    if result:
        print(result.to_dict())
    else:
        print("Batch not found")

    # Search by category
    print("\nSEARCH BY CATEGORY")
    for batch in inventory.search_by_category("Antibiotic"):
        print(batch.to_dict())

    # Sort by quantity
    print("\nSORT BY QUANTITY")
    for batch in inventory.sort_batches("quantity"):
        print(batch.to_dict())

    # Sort by expiry date
    print("\nSORT BY EXPIRY DATE")
    for batch in inventory.sort_batches("expiry_date"):
        print(batch.to_dict())

    # Test missing batch
    print("\nMISSING BATCH TEST")
    print(inventory.search_batch("B999"))

    # Test CSV processing if a filepath is supplied
    print("\nCSV INVENTORY PROCESSING")
    filepath = "inventory_logs.csv"

    try:
        result = process_inventory_logs(filepath)
        print(result)
    except (FileNotFoundError, ValueError) as error:
        print("CSV processing error:", error)


if __name__ == "__main__":
    main()
