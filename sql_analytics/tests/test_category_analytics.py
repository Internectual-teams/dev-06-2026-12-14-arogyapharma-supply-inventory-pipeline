"""Unit and integration tests for CTE/subquery medicine category stock analytics."""

import csv
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from sql_analytics.category_analytics import (
    CategoryAnalyticsError,
    load_queries,
    main,
    run_above_average_categories,
    run_category_stock_ranking,
)
from sql_analytics.ingest_inventory import ingest_csv_to_sqlite

HEADER = ["product_id", "category", "stock_level", "expiry_date", "status"]

BALANCED_ROWS = [
    HEADER,
    ["MED-101", "Antibiotics", "300", "2027-06-30", "active"],
    ["MED-102", "Antibiotics", "100", "2027-01-15", "low_stock"],
    ["MED-103", "Analgesics", "200", "2027-05-01", "Active"],
    ["MED-104", "Analgesics", "50", "2026-11-20", "expired"],
    ["MED-105", "Vitamins", "100", "2028-02-10", "active"],
    ["MED-106", "Dermatology", "0", "2026-10-01", "out_of_stock"],
]


class TestCategoryAnalytics(unittest.TestCase):
    """Tests covering CTE/subquery category ranking, edge cases, and CLI behavior."""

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

    def test_queries_contain_ctes_and_subqueries(self) -> None:
        queries = load_queries()
        self.assertIn("rank_categories_by_stock_volume", queries)
        self.assertIn("filter_above_average_categories", queries)

        for name, sql in queries.items():
            with self.subTest(query=name):
                upper_sql = sql.upper()
                self.assertIn("WITH ", upper_sql)
                self.assertGreaterEqual(upper_sql.count("SELECT"), 3)

    def test_rank_categories_by_stock_volume_metrics_and_order(self) -> None:
        self._ingest_rows(BALANCED_ROWS)
        results = run_category_stock_ranking(self.db_path)

        self.assertEqual(
            [row["category"] for row in results],
            ["Antibiotics", "Analgesics", "Vitamins", "Dermatology"],
        )

        antibiotics = results[0]
        self.assertEqual(antibiotics["total_records"], 2)
        self.assertEqual(antibiotics["distinct_products"], 2)
        self.assertEqual(antibiotics["total_stock"], 400)
        self.assertEqual(antibiotics["avg_stock_per_record"], 200.0)
        self.assertEqual(antibiotics["min_stock"], 100)
        self.assertEqual(antibiotics["max_stock"], 300)
        self.assertEqual(antibiotics["active_stock"], 300)
        self.assertEqual(antibiotics["at_risk_stock"], 100)
        self.assertEqual(antibiotics["zero_stock_count"], 0)
        self.assertEqual(antibiotics["stock_share_pct"], 53.33)
        self.assertEqual(antibiotics["stock_rank"], 1)
        self.assertEqual(antibiotics["dense_stock_rank"], 1)

        dermatology = results[3]
        self.assertEqual(dermatology["total_stock"], 0)
        self.assertEqual(dermatology["active_stock"], 0)
        self.assertEqual(dermatology["at_risk_stock"], 0)
        self.assertEqual(dermatology["zero_stock_count"], 1)
        self.assertEqual(dermatology["stock_share_pct"], 0.0)
        self.assertEqual(dermatology["stock_rank"], 4)

    def test_filter_above_average_categories(self) -> None:
        self._ingest_rows(BALANCED_ROWS)
        # Totals: Antibiotics=400, Analgesics=250, Vitamins=100, Dermatology=0 -> avg=187.5
        results = run_above_average_categories(self.db_path)

        self.assertEqual([row["category"] for row in results], ["Antibiotics", "Analgesics"])
        self.assertEqual(results[0]["overall_avg_category_stock"], 187.5)
        self.assertEqual(results[0]["active_record_count"], 1)
        self.assertEqual(results[0]["stock_rank"], 1)
        self.assertEqual(results[1]["stock_rank"], 2)

    def test_empty_dataset_returns_empty_results(self) -> None:
        self._ingest_rows([HEADER])

        self.assertEqual(run_category_stock_ranking(self.db_path), [])
        self.assertEqual(run_above_average_categories(self.db_path), [])

    def test_skewed_dataset_with_dominant_outlier_and_ties(self) -> None:
        skewed_rows = [
            HEADER,
            ["MED-1", "Antibiotics", "9900", "2027-12-31", "active"],
            ["MED-2", "Antivirals", "50", "2027-06-01", "active"],
            ["MED-3", "Cardiology", "50", "2027-06-01", "low_stock"],
            ["MED-4", "Dermatology", "0", "2027-01-01", "out_of_stock"],
        ]
        self._ingest_rows(skewed_rows)

        ranking = run_category_stock_ranking(self.db_path)
        self.assertEqual(
            [(r["category"], r["stock_rank"], r["dense_stock_rank"]) for r in ranking],
            [
                ("Antibiotics", 1, 1),
                ("Antivirals", 2, 2),
                ("Cardiology", 2, 2),
                ("Dermatology", 4, 3),
            ],
        )
        self.assertEqual(ranking[0]["stock_share_pct"], 99.0)
        self.assertEqual(ranking[1]["stock_share_pct"], 0.5)

        above_avg = run_above_average_categories(self.db_path)
        self.assertEqual([r["category"] for r in above_avg], ["Antibiotics"])
        self.assertEqual(above_avg[0]["overall_avg_category_stock"], 2500.0)

    def test_skewed_all_zero_stock_handles_division_safely(self) -> None:
        zero_rows = [
            HEADER,
            ["MED-1", "Antibiotics", "0", "2027-01-01", "out_of_stock"],
            ["MED-2", "Antibiotics", "0", "2027-01-02", "out_of_stock"],
            ["MED-3", "Analgesics", "0", "2027-01-03", "out_of_stock"],
        ]
        self._ingest_rows(zero_rows)

        ranking = run_category_stock_ranking(self.db_path)
        self.assertEqual(len(ranking), 2)
        for row in ranking:
            self.assertEqual(row["total_stock"], 0)
            self.assertEqual(row["stock_share_pct"], 0.0)
            self.assertEqual(row["stock_rank"], 1)
            self.assertEqual(row["dense_stock_rank"], 1)

        # Distinct products breaks tie deterministically (Antibiotics=2 > Analgesics=1).
        self.assertEqual([r["category"] for r in ranking], ["Antibiotics", "Analgesics"])
        self.assertEqual(run_above_average_categories(self.db_path), [])

    def test_single_category_skew_returns_100_percent_share(self) -> None:
        self._ingest_rows(
            [
                HEADER,
                ["MED-1", "Antibiotics", "120", "2027-08-01", "active"],
                ["MED-1", "Antibiotics", "80", "2027-09-01", "active"],
            ]
        )

        ranking = run_category_stock_ranking(self.db_path)
        self.assertEqual(len(ranking), 1)
        self.assertEqual(ranking[0]["distinct_products"], 1)
        self.assertEqual(ranking[0]["total_records"], 2)
        self.assertEqual(ranking[0]["stock_share_pct"], 100.0)
        self.assertEqual(ranking[0]["stock_rank"], 1)
        self.assertEqual(run_above_average_categories(self.db_path), [])

    def test_accepts_existing_connection_and_preserves_row_factory(self) -> None:
        self._ingest_rows(BALANCED_ROWS)
        conn = sqlite3.connect(self.db_path)
        try:
            results = run_category_stock_ranking(conn)
            self.assertEqual(len(results), 4)
            self.assertIsNone(conn.row_factory)
        finally:
            conn.close()

    def test_missing_db_and_invalid_schema_errors(self) -> None:
        with self.assertRaises(FileNotFoundError):
            run_category_stock_ranking(self.base_path / "missing.db")

        bad_db = self.base_path / "bad.db"
        conn = sqlite3.connect(bad_db)
        try:
            with conn:
                conn.execute("CREATE TABLE other_table (x INT);")
        finally:
            conn.close()

        with self.assertRaisesRegex(CategoryAnalyticsError, "missing or has an invalid schema"):
            run_category_stock_ranking(bad_db)

    def test_cli_execution_and_direct_script_run(self) -> None:
        self._ingest_rows(BALANCED_ROWS)
        self.assertEqual(main(["--db", str(self.db_path), "--query", "ranking"]), 0)
        self.assertEqual(main(["--db", str(self.base_path / "missing.db")]), 1)

        script_path = Path(__file__).resolve().parent.parent / "category_analytics.py"
        result = subprocess.run(
            [
                sys.executable,
                str(script_path),
                "--db",
                str(self.db_path),
                "--query",
                "above-average",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual([r["category"] for r in payload], ["Antibiotics", "Analgesics"])


if __name__ == "__main__":
    unittest.main()
