import unittest

from inventory_service.inventory_manager import validate_inventory_record


class TestInventoryService(unittest.TestCase):

    def setUp(self):
        self.record = {
            "product_id": "MED001",
            "category": "Pain Relief",
            "stock_level": 100,
            "expiry_date": "2028-12-31",
            "status": "available"
        }

    def test_valid_record(self):
        self.assertTrue(validate_inventory_record(self.record))

    def test_missing_field(self):
        record = self.record.copy()
        del record["product_id"]

        self.assertFalse(validate_inventory_record(record))

    def test_negative_stock(self):
        record = self.record.copy()
        record["stock_level"] = -10

        self.assertFalse(validate_inventory_record(record))

    def test_invalid_expiry(self):
        record = self.record.copy()
        record["expiry_date"] = "invalid"

        self.assertFalse(validate_inventory_record(record))


if __name__ == "__main__":
    unittest.main()