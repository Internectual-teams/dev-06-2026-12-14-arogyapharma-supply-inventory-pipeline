"""Unit, edge-case, and query-plan tests for SQL window-function analytics."""

import csv
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from sql_analytics.category_analytics import CategoryAnalyticsError, load_queries
from sql_analytics.ingest_inventory import ingest_csv_to_sqlite
from sql_analytics.window_analytics import (
    DEFAULT_WINDOW_SQL_PATH,
    explain_window_query_plan,
    main,
    run_expiry_running_totals,
    run_partitioned_stock_distribution,
)

HEADER = ["product_id", "category", "stock_level", "expiry_date", "status"]

SAMPLE_ROWS = [
    HEADER,
    ["MED-101", "Antibiotics", "300", "2027-06-30", "active"],
    ["MED-102", "Antibiotics", "100", "2027-01-15", "low_stock"],
    ["MED-103", "Antibiotics", "100", "2027-01-15", "active"],
    ["MED-201", "Analgesics", "250", "2026-12-01", "active"],
    ["MED-202", "Analgesics", "50", "2027-04-01", "low_stock"],
    ["MED-301", "Dermatology", "0", "2026-10-01", "out_of_stock"],
]


class TestWindowAnalytics(unittest.TestCase):
    """Tests covering partitioned window rankings, running totals, and optimization."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.base_path = Path(self.temp_dir.name)
        self.csv_path = self.base_path / "cleaned_inventory.csv"
        self.db_path = self.base_path / "arogya_inventory.db"

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def _ingest_rows(self, rows: list[list[str]]) -> Path:
        with self.csv_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle)
            writer.writerows(rows)
        ingest_csv_to_sqlite(self.csv_path, self.db_path, mode="replace")
        return self.db_path

    def test_queries_use_window_functions_partition_by_and_order_by(self) -> None:
        queries = load_queries(DEFAULT_WINDOW_SQL_PATH)
        self.assertIn("partitioned_stock_distribution", queries)
        self.assertIn("expiry_stock_running_totals", queries)

        for name, sql in queries.items():
            with self.subTest(query=name):
                upper_sql = sql.upper()
                self.assertIn("ROW_NUMBER()", upper_sql)
                self.assertIn("RANK()", upper_sql)
                self.assertIn("SUM(", upper_sql)
                self.assertIn("OVER (", upper_sql)
                self.assertIn("PARTITION BY", upper_sql)
                self.assertIn("ORDER BY", upper_sql)

    def test_partitioned_stock_distribution_rankings_and_running_totals(self) -> None:
        self._ingest_rows(SAMPLE_ROWS)
        results = run_partitioned_stock_distribution(self.db_path)

        # Preserves all 6 rows without collapsing groups.
        self.assertEqual(len(results), 6)

        analgesics = [row for row in results if row["category"] == "Analgesics"]
        self.assertEqual(
            [
                (
                    r["product_id"],
                    r["category_row_number"],
                    r["category_stock_rank"],
                    r["category_running_stock"],
                    r["category_total_stock"],
                    r["category_stock_pct"],
                )
                for r in analgesics
            ],
            [
                ("MED-201", 1, 1, 250, 300, 83.33),
                ("MED-202", 2, 2, 300, 300, 16.67),
            ],
        )

        # Antibiotics has tied stock_level=100: ROW_NUMBER increments, RANK ties,
        # and ROWS frame running total accumulates row-by-row (300 -> 400 -> 500).
        antibiotics = [row for row in results if row["category"] == "Antibiotics"]
        self.assertEqual(
            [
                (
                    r["product_id"],
                    r["category_row_number"],
                    r["category_stock_rank"],
                    r["category_running_stock"],
                    r["category_total_stock"],
                    r["category_stock_pct"],
                )
                for r in antibiotics
            ],
            [
                ("MED-101", 1, 1, 300, 500, 60.0),
                ("MED-102", 2, 2, 400, 500, 20.0),
                ("MED-103", 3, 2, 500, 500, 20.0),
            ],
        )

        dermatology = [row for row in results if row["category"] == "Dermatology"]
        self.assertEqual(dermatology[0]["category_stock_pct"], 0.0)
        self.assertEqual(dermatology[0]["category_running_stock"], 0)
        self.assertEqual(dermatology[0]["category_row_number"], 1)

    def test_expiry_running_totals_partitioned_and_global(self) -> None:
        self._ingest_rows(SAMPLE_ROWS)
        results = run_expiry_running_totals(self.db_path)

        antibiotics = [row for row in results if row["category"] == "Antibiotics"]
        self.assertEqual(
            [
                (
                    r["product_id"],
                    r["expiry_date"],
                    r["expiry_sequence"],
                    r["expiry_rank"],
                    r["category_cumulative_expiring_stock"],
                )
                for r in antibiotics
            ],
            [
                ("MED-102", "2027-01-15", 1, 1, 100),
                ("MED-103", "2027-01-15", 2, 1, 200),
                ("MED-101", "2027-06-30", 3, 3, 500),
            ],
        )

        # Verify global cumulative stock ordered chronologically reaches total=800.
        ordered_global = sorted(results, key=lambda r: (r["expiry_date"], r["id"]))
        self.assertEqual(
            [r["global_cumulative_stock"] for r in ordered_global],
            [0, 250, 350, 450, 500, 800],
        )

    def test_empty_and_all_zero_edge_cases(self) -> None:
        self._ingest_rows([HEADER])
        self.assertEqual(run_partitioned_stock_distribution(self.db_path), [])
        self.assertEqual(run_expiry_running_totals(self.db_path), [])

        self._ingest_rows(
            [
                HEADER,
                ["MED-1", "Vitamins", "0", "2027-01-01", "out_of_stock"],
                ["MED-2", "Vitamins", "0", "2027-02-01", "out_of_stock"],
            ]
        )
        results = run_partitioned_stock_distribution(self.db_path)
        self.assertEqual(
            [(r["category_row_number"], r["category_stock_rank"], r["category_stock_pct"]) for r in results],
            [(1, 1, 0.0), (2, 1, 0.0)],
        )

    def test_composite_indexes_and_query_plan_optimization(self) -> None:
        self._ingest_rows(SAMPLE_ROWS)

        conn = sqlite3.connect(self.db_path)
        try:
            indexes = {
                row[0]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='index';"
                ).fetchall()
            }
            self.assertIn("idx_inventory_category_stock", indexes)
            self.assertIn("idx_inventory_category_expiry", indexes)
        finally:
            conn.close()

        stock_plan = explain_window_query_plan(
            self.db_path, query_name="partitioned_stock_distribution"
        )
        stock_details = " ".join(str(row.get("detail", "")) for row in stock_plan)
        self.assertIn("idx_inventory_category_stock", stock_details)

        expiry_plan = explain_window_query_plan(
            self.db_path, query_name="expiry_stock_running_totals"
        )
        expiry_details = " ".join(str(row.get("detail", "")) for row in expiry_plan)
        self.assertIn("idx_inventory_category_expiry", expiry_details)

    def test_handles_large_dataset_efficiently(self) -> None:
        categories = ["Antibiotics", "Analgesics", "Antivirals", "Cardiology", "Vitamins"]
        large_rows = [HEADER] + [
            [
                f"MED-{i:04d}",
                categories[i % len(categories)],
                str((i * 17) % 500),
                f"2027-{(i % 12) + 1:02d}-{(i % 28) + 1:02d}",
                "active",
            ]
            for i in range(1000)
        ]
        self._ingest_rows(large_rows)

        results = run_partitioned_stock_distribution(self.db_path)
        self.assertEqual(len(results), 1000)
        # First item in each category always starts at row number 1 and rank 1.
        first_per_category = [r for r in results if r["category_row_number"] == 1]
        self.assertEqual(len(first_per_category), len(categories))
        self.assertTrue(all(r["category_stock_rank"] == 1 for r in first_per_category))

    def test_missing_db_invalid_schema_and_cli(self) -> None:
        with self.assertRaises(FileNotFoundError):
            run_partitioned_stock_distribution(self.base_path / "missing.db")

        bad_db = self.base_path / "bad.db"
        conn = sqlite3.connect(bad_db)
        try:
            with conn:
                conn.execute("CREATE TABLE unrelated (id INT);")
        finally:
            conn.close()

        with self.assertRaisesRegex(CategoryAnalyticsError, "missing or has an invalid schema"):
            run_expiry_running_totals(bad_db)

        self._ingest_rows(SAMPLE_ROWS)
        self.assertEqual(main(["--db", str(self.db_path), "--query", "distribution"]), 0)
        self.assertEqual(main(["--db", str(self.base_path / "missing.db")]), 1)

        script_path = Path(__file__).resolve().parent.parent / "window_analytics.py"
        result = subprocess.run(
            [
                sys.executable,
                str(script_path),
                "--db",
                str(self.db_path),
                "--query",
                "expiry-trends",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(len(payload), 6)


if __name__ == "__main__":
    unittest.main()
