"""Unit and integration tests for SQLite inventory CSV ingestion."""

import csv
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from sql_analytics.db_schema import (
    EXPECTED_SCHEMA,
    INVENTORY_TABLE_NAME,
    get_table_schema,
    verify_table_schema,
)
from sql_analytics.ingest_inventory import (
    InventoryIngestionError,
    ingest_csv_to_sqlite,
    main,
)


SAMPLE_ROWS = [
    ["product_id", "category", "stock_level", "expiry_date", "status"],
    ["MED-101", "Antibiotics", "150", "2027-06-30", "active"],
    ["MED-102", "Analgesics", "0", "2026-12-31", "out_of_stock"],
    ["MED-103", "Antivirals", "42", "2027/03/15", "low_stock"],
    ["MED-101", "Antibiotics", "75", "2027-09-01", "active"],
]


class TestIngestInventory(unittest.TestCase):
    """Tests covering DB creation, accurate ingestion, data types, and error handling."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.base_path = Path(self.temp_dir.name)
        self.csv_path = self.base_path / "cleaned_inventory.csv"
        self.db_path = self.base_path / "nested" / "arogya_inventory.db"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _write_csv(self, rows: list[list[str]], encoding: str = "utf-8") -> Path:
        with self.csv_path.open("w", encoding=encoding, newline="") as handle:
            writer = csv.writer(handle)
            writer.writerows(rows)
        return self.csv_path

    def test_creates_database_table_and_ingests_all_records(self) -> None:
        self._write_csv(SAMPLE_ROWS, encoding="utf-8-sig")

        summary = ingest_csv_to_sqlite(self.csv_path, self.db_path)

        self.assertTrue(self.db_path.is_file())
        self.assertEqual(summary["rows_ingested"], 4)
        self.assertEqual(summary["table_name"], INVENTORY_TABLE_NAME)
        self.assertEqual(summary["mode"], "replace")

        conn = sqlite3.connect(self.db_path)
        try:
            tables = {
                row[0]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table';"
                ).fetchall()
            }
            self.assertIn(INVENTORY_TABLE_NAME, tables)

            rows = conn.execute(
                "SELECT product_id, category, stock_level, expiry_date, status "
                f"FROM {INVENTORY_TABLE_NAME} ORDER BY id;"
            ).fetchall()
            self.assertEqual(
                rows,
                [
                    ("MED-101", "Antibiotics", 150, "2027-06-30", "active"),
                    ("MED-102", "Analgesics", 0, "2026-12-31", "out_of_stock"),
                    ("MED-103", "Antivirals", 42, "2027-03-15", "low_stock"),
                    ("MED-101", "Antibiotics", 75, "2027-09-01", "active"),
                ],
            )
        finally:
            conn.close()

    def test_schema_and_runtime_sqlite_data_types(self) -> None:
        self._write_csv(SAMPLE_ROWS)
        ingest_csv_to_sqlite(self.csv_path, self.db_path)

        conn = sqlite3.connect(self.db_path)
        try:
            self.assertTrue(verify_table_schema(conn))
            schema = get_table_schema(conn)
            self.assertEqual(
                {col["name"]: col["type"] for col in schema},
                EXPECTED_SCHEMA,
            )

            non_pk_notnull = {col["name"]: col["notnull"] for col in schema if not col["pk"]}
            self.assertEqual(
                non_pk_notnull,
                {
                    "product_id": True,
                    "category": True,
                    "stock_level": True,
                    "expiry_date": True,
                    "status": True,
                },
            )

            type_rows = conn.execute(
                "SELECT typeof(id), typeof(product_id), typeof(category), "
                "typeof(stock_level), typeof(expiry_date), typeof(status) "
                f"FROM {INVENTORY_TABLE_NAME};"
            ).fetchall()
            self.assertEqual(len(type_rows), 4)
            for row in type_rows:
                self.assertEqual(
                    row,
                    ("integer", "text", "text", "integer", "text", "text"),
                )
        finally:
            conn.close()

    def test_replace_and_append_modes(self) -> None:
        self._write_csv(SAMPLE_ROWS)
        ingest_csv_to_sqlite(self.csv_path, self.db_path, mode="replace")
        # Re-running in replace mode should stay at 4 rows (idempotent).
        ingest_csv_to_sqlite(self.csv_path, self.db_path, mode="replace")
        # Appending once more should bring row count to 8.
        summary = ingest_csv_to_sqlite(self.csv_path, self.db_path, mode="append")
        self.assertEqual(summary["rows_ingested"], 4)

        conn = sqlite3.connect(self.db_path)
        try:
            count = conn.execute(f"SELECT COUNT(*) FROM {INVENTORY_TABLE_NAME};").fetchone()[0]
            self.assertEqual(count, 8)
        finally:
            conn.close()

    def test_missing_csv_raises_file_not_found(self) -> None:
        with self.assertRaises(FileNotFoundError):
            ingest_csv_to_sqlite(self.base_path / "does_not_exist.csv", self.db_path)

    def test_empty_csv_raises_ingestion_error(self) -> None:
        self.csv_path.write_text("", encoding="utf-8")
        with self.assertRaises(InventoryIngestionError):
            ingest_csv_to_sqlite(self.csv_path, self.db_path)

    def test_missing_required_column_raises_error(self) -> None:
        self._write_csv(
            [
                ["product_id", "category", "stock_level", "status"],
                ["MED-101", "Antibiotics", "10", "active"],
            ]
        )
        with self.assertRaisesRegex(InventoryIngestionError, "expiry_date"):
            ingest_csv_to_sqlite(self.csv_path, self.db_path)

    def test_invalid_stock_level_raises_error(self) -> None:
        bad_values = ["not_a_number", "12.5", "-5", "", "1_000"]
        for bad_val in bad_values:
            with self.subTest(stock_level=bad_val):
                self._write_csv(
                    [
                        ["product_id", "category", "stock_level", "expiry_date", "status"],
                        ["MED-101", "Antibiotics", bad_val, "2027-01-01", "active"],
                    ]
                )
                with self.assertRaises(InventoryIngestionError):
                    ingest_csv_to_sqlite(self.csv_path, self.db_path)

    def test_invalid_expiry_date_raises_error(self) -> None:
        self._write_csv(
            [
                ["product_id", "category", "stock_level", "expiry_date", "status"],
                ["MED-101", "Antibiotics", "10", "31-99-2027", "active"],
            ]
        )
        with self.assertRaisesRegex(InventoryIngestionError, "expiry_date"):
            ingest_csv_to_sqlite(self.csv_path, self.db_path)

    def test_blank_required_text_raises_error(self) -> None:
        self._write_csv(
            [
                ["product_id", "category", "stock_level", "expiry_date", "status"],
                ["MED-101", "   ", "10", "2027-01-01", "active"],
            ]
        )
        with self.assertRaisesRegex(InventoryIngestionError, "category"):
            ingest_csv_to_sqlite(self.csv_path, self.db_path)

    def test_extra_columns_in_row_raises_error(self) -> None:
        self._write_csv(
            [
                ["product_id", "category", "stock_level", "expiry_date", "status"],
                ["MED-101", "Antibiotics", "10", "2027-01-01", "active", "unexpected"],
            ]
        )
        with self.assertRaises(InventoryIngestionError):
            ingest_csv_to_sqlite(self.csv_path, self.db_path)

    def test_invalid_mode_raises_value_error(self) -> None:
        self._write_csv(SAMPLE_ROWS)
        with self.assertRaises(ValueError):
            ingest_csv_to_sqlite(self.csv_path, self.db_path, mode="upsert")

    def test_failed_replace_preserves_existing_database(self) -> None:
        self._write_csv(SAMPLE_ROWS)
        ingest_csv_to_sqlite(self.csv_path, self.db_path, mode="replace")

        self._write_csv(
            [
                ["product_id", "category", "stock_level", "expiry_date", "status"],
                ["MED-999", "Broken", "invalid_int", "2027-01-01", "active"],
            ]
        )
        with self.assertRaises(InventoryIngestionError):
            ingest_csv_to_sqlite(self.csv_path, self.db_path, mode="replace")

        conn = sqlite3.connect(self.db_path)
        try:
            count = conn.execute(f"SELECT COUNT(*) FROM {INVENTORY_TABLE_NAME};").fetchone()[0]
            self.assertEqual(count, 4)
        finally:
            conn.close()

    def test_cli_main_exit_codes(self) -> None:
        self._write_csv(SAMPLE_ROWS)
        exit_ok = main(["--csv", str(self.csv_path), "--db", str(self.db_path)])
        self.assertEqual(exit_ok, 0)

        exit_err = main(
            ["--csv", str(self.base_path / "missing.csv"), "--db", str(self.db_path)]
        )
        self.assertEqual(exit_err, 1)

    def test_direct_script_execution_succeeds(self) -> None:
        self._write_csv(SAMPLE_ROWS)
        script_path = Path(__file__).resolve().parent.parent / "ingest_inventory.py"
        result = subprocess.run(
            [
                sys.executable,
                str(script_path),
                "--csv",
                str(self.csv_path),
                "--db",
                str(self.db_path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        self.assertIn("Loaded 4 row(s)", result.stdout)
        self.assertTrue(self.db_path.is_file())

    def test_headers_only_csv_creates_empty_table(self) -> None:
        self._write_csv([SAMPLE_ROWS[0]])
        summary = ingest_csv_to_sqlite(self.csv_path, self.db_path)
        self.assertEqual(summary["rows_ingested"], 0)

        conn = sqlite3.connect(self.db_path)
        try:
            self.assertTrue(verify_table_schema(conn))
            count = conn.execute(f"SELECT COUNT(*) FROM {INVENTORY_TABLE_NAME};").fetchone()[0]
            self.assertEqual(count, 0)
        finally:
            conn.close()

    def test_append_to_incompatible_schema_fails_before_insert(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        try:
            with conn:
                conn.execute(f"CREATE TABLE {INVENTORY_TABLE_NAME} (legacy_col TEXT);")
                conn.execute(f"INSERT INTO {INVENTORY_TABLE_NAME} VALUES ('keep');")
        finally:
            conn.close()

        self._write_csv(SAMPLE_ROWS)
        with self.assertRaisesRegex(InventoryIngestionError, "Schema verification failed"):
            ingest_csv_to_sqlite(self.csv_path, self.db_path, mode="append")

        conn = sqlite3.connect(self.db_path)
        try:
            rows = conn.execute(f"SELECT legacy_col FROM {INVENTORY_TABLE_NAME};").fetchall()
            self.assertEqual(rows, [("keep",)])
        finally:
            conn.close()

    def test_supports_advanced_sql_cte_and_window_queries(self) -> None:
        self._write_csv(SAMPLE_ROWS)
        ingest_csv_to_sqlite(self.csv_path, self.db_path)

        conn = sqlite3.connect(self.db_path)
        try:
            results = conn.execute(
                f"""
                WITH category_totals AS (
                    SELECT
                        category,
                        SUM(stock_level) AS total_stock
                    FROM {INVENTORY_TABLE_NAME}
                    GROUP BY category
                )
                SELECT
                    category,
                    total_stock,
                    RANK() OVER (ORDER BY total_stock DESC) AS stock_rank
                FROM category_totals
                ORDER BY stock_rank, category;
                """
            ).fetchall()
            self.assertEqual(
                results,
                [
                    ("Antibiotics", 225, 1),
                    ("Antivirals", 42, 2),
                    ("Analgesics", 0, 3),
                ],
            )
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
