import os
import tempfile
import unittest

from main import run_pipeline


class TestIntegratedPipeline(unittest.TestCase):

    def test_complete_pipeline(self):
        with tempfile.TemporaryDirectory() as folder:
            input_path = os.path.join(folder, "input.json")
            output_path = os.path.join(folder, "cleaned.csv")
            database_path = os.path.join(folder, "inventory.db")

            with open(input_path, "w", encoding="utf-8") as file:
                file.write("""
                [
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
                        "stock_level": 20,
                        "expiry_date": "2028-06-30",
                        "status": "low_stock"
                    }
                ]
                """)

            result = run_pipeline(
                input_path,
                output_path,
                database_path
            )

            self.assertEqual(result["inventory_records"], 2)
            self.assertTrue(os.path.exists(output_path))
            self.assertTrue(os.path.exists(database_path))
            self.assertEqual(result["sql_analytics"]["total_stock"], 120)


if __name__ == "__main__":
    unittest.main()