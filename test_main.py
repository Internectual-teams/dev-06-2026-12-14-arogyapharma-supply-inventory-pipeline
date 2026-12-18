
"""Unit tests for SD-063-W2-02 inventory validation pipeline."""

import unittest

from main import (
    validate_inventory_record,
    validate_inventory_set,
    validate_inventory_batch
)


class TestInventoryValidation(unittest.TestCase):

    def setUp(self):
        self.valid_record = {
            "batch_id": "MED001",
            "medicine_name": "Paracetamol",
            "category": "Pain Relief",
            "quantity": 100,
            "expiry_date": "2027-12-31"
        }

    def test_valid_inventory_record(self):
        valid, errors = validate_inventory_record(self.valid_record)
        self.assertTrue(valid)
        self.assertEqual(errors, [])

    def test_missing_required_field(self):
        record = self.valid_record.copy()
        del record["batch_id"]

        valid, errors = validate_inventory_record(record)
        self.assertFalse(valid)
        self.assertTrue(errors)

    def test_empty_medicine_name(self):
        record = self.valid_record.copy()
        record["medicine_name"] = ""

        valid, errors = validate_inventory_record(record)
        self.assertFalse(valid)

    def test_negative_quantity(self):
        record = self.valid_record.copy()
        record["quantity"] = -10

        valid, errors = validate_inventory_record(record)
        self.assertFalse(valid)

    def test_invalid_quantity_type(self):
        record = self.valid_record.copy()
        record["quantity"] = "100"

        valid, errors = validate_inventory_record(record)
        self.assertFalse(valid)

    def test_boolean_quantity_rejected(self):
        record = self.valid_record.copy()
        record["quantity"] = True

        valid, errors = validate_inventory_record(record)
        self.assertFalse(valid)

    def test_invalid_expiry_date(self):
        record = self.valid_record.copy()
        record["expiry_date"] = "31-12-2027"

        valid, errors = validate_inventory_record(record)
        self.assertFalse(valid)

    def test_invalid_dictionary_input(self):
        valid, errors = validate_inventory_record("invalid")

        self.assertFalse(valid)
        self.assertTrue(errors)

    def test_extra_field_rejected(self):
        record = self.valid_record.copy()
        record["unknown"] = "value"

        valid, errors = validate_inventory_record(record)
        self.assertFalse(valid)

    def test_valid_inventory_set(self):
        valid, errors = validate_inventory_set(
            {"MED001", "MED002", "MED003"}
        )

        self.assertTrue(valid)
        self.assertEqual(errors, [])

    def test_invalid_inventory_set(self):
        valid, errors = validate_inventory_set(
            {"MED001", ""}
        )

        self.assertFalse(valid)

    def test_non_set_input(self):
        valid, errors = validate_inventory_set(["MED001"])

        self.assertFalse(valid)

    def test_valid_inventory_batch(self):
        valid, errors = validate_inventory_batch([
            self.valid_record,
            {
                **self.valid_record,
                "batch_id": "MED002"
            }
        ])

        self.assertTrue(valid)
        self.assertEqual(errors, [])

    def test_duplicate_batch_ids(self):
        valid, errors = validate_inventory_batch([
            self.valid_record,
            self.valid_record.copy()
        ])

        self.assertFalse(valid)
        self.assertTrue(any("Duplicate" in error for error in errors))

    def test_invalid_record_in_batch(self):
        invalid_record = self.valid_record.copy()
        invalid_record["quantity"] = -5

        valid, errors = validate_inventory_batch([
            self.valid_record,
            invalid_record
        ])

        self.assertFalse(valid)
        self.assertTrue(errors)

    def test_empty_batch(self):
        valid, errors = validate_inventory_batch([])

        self.assertTrue(valid)
        self.assertEqual(errors, [])

    def test_invalid_batch_input(self):
        valid, errors = validate_inventory_batch("invalid")

        self.assertFalse(valid)
        self.assertTrue(errors)


if __name__ == "__main__":
    unittest.main()
