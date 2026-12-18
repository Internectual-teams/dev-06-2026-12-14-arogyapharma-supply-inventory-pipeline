import unittest

from eda_pipeline.data_cleaning import (
    clean_inventory_data,
    generate_inventory_summary
)


class TestEDAPipeline(unittest.TestCase):

    def setUp(self):
        self.records = [
            {
                "product_id": "MED001",
                "category": "Pain Relief",
                "stock_level": 100,
                "expiry_date": "2028-12-31",
                "status": "available"
            },
            {
                "product_id": "MED002",
                "category": "Antibiotic",
                "stock_level": 50,
                "expiry_date": "2028-06-30",
                "status": "low_stock"
            }
        ]

    def test_clean_inventory(self):
        result = clean_inventory_data(self.records)

        self.assertEqual(len(result), 2)

    def test_duplicate_removal(self):
        result = clean_inventory_data(
            self.records + [self.records[0]]
        )

        self.assertEqual(len(result), 2)

    def test_invalid_record_removal(self):
        records = self.records + [{"product_id": ""}]

        result = clean_inventory_data(records)

        self.assertEqual(len(result), 2)

    def test_inventory_summary(self):
        result = generate_inventory_summary(self.records)

        self.assertEqual(result["total_records"], 2)
        self.assertEqual(result["total_stock"], 150)


if __name__ == "__main__":
    unittest.main()