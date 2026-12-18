
    import unittest
    import json
    import tempfile
    import os
    from unittest.mock import patch

    import main


    class TestMockAPI(unittest.TestCase):

        def setUp(self):
            self.temp_dir = tempfile.TemporaryDirectory()
            self.data_file = os.path.join(
                self.temp_dir.name, "inventory_data.json"
            )

            sample_data = [
                {
                    "batch_id": "MED001",
                    "medicine_name": "Paracetamol",
                    "category": "Pain Relief",
                    "quantity": 100,
                    "expiry_date": "2027-12-31"
                }
            ]

            with open(self.data_file, "w", encoding="utf-8") as file:
                json.dump(sample_data, file)

            self.patch_file = patch.object(
                main, "DATA_FILE", self.data_file
            )
            self.patch_file.start()

        def tearDown(self):
            self.patch_file.stop()
            self.temp_dir.cleanup()

        def test_get_all_inventory(self):
            response = main.mock_api_request("GET", "/inventory")

            self.assertEqual(response["status_code"], 200)
            self.assertTrue(response["success"])
            self.assertEqual(len(response["data"]), 1)

        def test_get_single_batch(self):
            response = main.mock_api_request(
                "GET", "/inventory/MED001"
            )

            self.assertEqual(response["status_code"], 200)
            self.assertEqual(response["data"]["batch_id"], "MED001")

        def test_create_batch(self):
            payload = {
                "batch_id": "MED002",
                "medicine_name": "Amoxicillin",
                "category": "Antibiotic",
                "quantity": 250,
                "expiry_date": "2028-06-30"
            }

            response = main.mock_api_request(
                "POST", "/inventory", payload
            )

            self.assertEqual(response["status_code"], 201)

        def test_duplicate_batch(self):
            payload = {
                "batch_id": "MED001",
                "medicine_name": "Paracetamol"
            }

            response = main.mock_api_request(
                "POST", "/inventory", payload
            )

            self.assertEqual(response["status_code"], 409)

        def test_update_batch(self):
            payload = {"quantity": 200}

            response = main.mock_api_request(
                "PUT", "/inventory/MED001", payload
            )

            self.assertEqual(response["status_code"], 200)
            self.assertEqual(response["data"]["quantity"], 200)

        def test_delete_batch(self):
            response = main.mock_api_request(
                "DELETE", "/inventory/MED001"
            )

            self.assertEqual(response["status_code"], 200)

        def test_missing_batch(self):
            response = main.mock_api_request(
                "GET", "/inventory/MED999"
            )

            self.assertEqual(response["status_code"], 404)

        def test_invalid_method(self):
            response = main.mock_api_request(
                "PATCH", "/inventory"
            )

            self.assertEqual(response["status_code"], 405)


    if __name__ == "__main__":
        unittest.main()
