"""Unit and integration tests for cohort retention and lifecycle funnel analytics."""

import csv
from datetime import date
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from sql_analytics.category_analytics import CategoryAnalyticsError
from sql_analytics.ingest_inventory import ingest_csv_to_sqlite
from sql_analytics.lifecycle_analytics import (
    format_tabular_report,
    main,
    run_expiry_cohort_retention,
    run_inventory_lifecycle_funnel,
    run_restocking_action_funnel,
)

HEADER = ["product_id", "category", "stock_level", "expiry_date", "status"]
REF_DATE = "2026-12-18"

# Carefully constructed 8-item dataset relative to REF_DATE = 2026-12-18:
# Stage 1 (Catalogued): 8 items, 630 units
# Stage 2 (Unexpired):  6 items (excludes MED-101 past date, MED-102 status=expired), 470 units
# Stage 3 (In-Stock):   5 items (excludes MED-103 stock=0/out_of_stock), 470 units
# Stage 4 (Healthy>=50):3 items (MED-106=150, MED-107=200, MED-108=60; excludes MED-104 low_stock, MED-105 stock=20), 410 units
LIFECYCLE_ROWS = [
    HEADER,
    ["MED-101", "Antibiotics", "100", "2026-11-10", "active"],        # expired by date
    ["MED-102", "Antibiotics", "60", "2027-01-05", "expired"],        # expired by status
    ["MED-103", "Analgesics", "0", "2027-01-10", "out_of_stock"],     # out of stock (unexpired)
    ["MED-104", "Analgesics", "40", "2027-01-12", "low_stock"],       # expiring soon (<30d) + low_stock
    ["MED-105", "Vitamins", "20", "2027-02-20", "active"],            # unexpired, < threshold 50
    ["MED-106", "Vitamins", "150", "2027-02-25", "active"],           # healthy
    ["MED-107", "Antibiotics", "200", "2027-06-30", "active"],        # healthy
    ["MED-108", "Cardiology", "60", "2027-06-15", "active"],          # healthy
]


class TestLifecycleAnalytics(unittest.TestCase):
    """Tests covering cohort retention, lifecycle funnels, restock simulation, and CLI."""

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

    def test_expiry_cohort_retention_metrics(self) -> None:
        self._ingest_rows(LIFECYCLE_ROWS)
        cohorts = run_expiry_cohort_retention(
            self.db_path, reference_date=REF_DATE, expiry_window_days=30
        )

        self.assertEqual(
            [c["cohort_month"] for c in cohorts],
            ["2026-11", "2027-01", "2027-02", "2027-06"],
        )

        nov = cohorts[0]
        self.assertEqual(nov["cohort_size"], 1)
        self.assertEqual(nov["retained_count"], 0)
        self.assertEqual(nov["lost_or_depleted_count"], 1)
        self.assertEqual(nov["item_retention_pct"], 0.0)
        self.assertEqual(nov["stock_retention_pct"], 0.0)

        # 2027-01 has MED-102 (expired), MED-103 (out_of_stock), MED-104 (retained, expiring in 25d).
        jan = cohorts[1]
        self.assertEqual(jan["cohort_size"], 3)
        self.assertEqual(jan["total_cohort_stock"], 100)
        self.assertEqual(jan["retained_count"], 1)
        self.assertEqual(jan["expiring_soon_count"], 1)
        self.assertEqual(jan["lost_or_depleted_count"], 2)
        self.assertEqual(jan["retained_stock"], 40)
        self.assertEqual(jan["item_retention_pct"], 33.33)
        self.assertEqual(jan["stock_retention_pct"], 40.0)

        feb = cohorts[2]
        self.assertEqual(feb["cohort_size"], 2)
        self.assertEqual(feb["retained_count"], 2)
        self.assertEqual(feb["expiring_soon_count"], 0)
        self.assertEqual(feb["item_retention_pct"], 100.0)
        self.assertEqual(feb["stock_retention_pct"], 100.0)

    def test_inventory_lifecycle_funnel_conversion_and_dropoffs(self) -> None:
        self._ingest_rows(LIFECYCLE_ROWS)
        funnel = run_inventory_lifecycle_funnel(
            self.db_path, reference_date=REF_DATE, healthy_stock_threshold=50
        )

        self.assertEqual(len(funnel), 4)
        self.assertEqual(
            [
                (
                    s["stage_order"],
                    s["stage_name"],
                    s["item_count"],
                    s["total_units"],
                    s["drop_off_count"],
                    s["step_conversion_pct"],
                    s["step_drop_off_pct"],
                    s["overall_retention_pct"],
                )
                for s in funnel
            ],
            [
                (1, "Catalogued Inventory", 8, 630, 0, 100.0, 0.0, 100.0),
                (2, "Unexpired Stock", 6, 470, 2, 75.0, 25.0, 75.0),
                (3, "Available In-Stock", 5, 470, 1, 83.33, 16.67, 62.5),
                (4, "Healthy Active Stock", 3, 410, 2, 60.0, 40.0, 37.5),
            ],
        )

    def test_restocking_action_funnel_simulates_order_priorities(self) -> None:
        self._ingest_rows(LIFECYCLE_ROWS)
        restock = run_restocking_action_funnel(
            self.db_path,
            reference_date=REF_DATE,
            expiry_window_days=30,
            healthy_stock_threshold=50,
            target_stock_level=100,
        )

        by_cat = {row["category"]: row for row in restock}
        # Antibiotics: MED-101 expired (+100), MED-102 expired (+100), MED-107 healthy (0) => 200 units
        self.assertEqual(by_cat["Antibiotics"]["expiry_replacement_count"], 2)
        self.assertEqual(by_cat["Antibiotics"]["healthy_count"], 1)
        self.assertEqual(by_cat["Antibiotics"]["total_units_to_order"], 200)
        self.assertEqual(by_cat["Antibiotics"]["restock_need_pct"], 66.67)

        # Analgesics: MED-103 out_of_stock (+100), MED-104 low_stock 40 (+60) => 160 units
        self.assertEqual(by_cat["Analgesics"]["emergency_restock_count"], 1)
        self.assertEqual(by_cat["Analgesics"]["preventive_restock_count"], 1)
        self.assertEqual(by_cat["Analgesics"]["total_units_to_order"], 160)
        self.assertEqual(by_cat["Analgesics"]["restock_need_pct"], 100.0)

        # Vitamins: MED-105 stock=20 (+80), MED-106 healthy (0) => 80 units
        self.assertEqual(by_cat["Vitamins"]["preventive_restock_count"], 1)
        self.assertEqual(by_cat["Vitamins"]["healthy_count"], 1)
        self.assertEqual(by_cat["Vitamins"]["total_units_to_order"], 80)

        # Cardiology: MED-108 healthy => 0 units
        self.assertEqual(by_cat["Cardiology"]["action_required_count"], 0)
        self.assertEqual(by_cat["Cardiology"]["total_units_to_order"], 0)

    def test_empty_dataset_and_zero_stock_edge_cases(self) -> None:
        self._ingest_rows([HEADER])

        self.assertEqual(
            run_expiry_cohort_retention(self.db_path, reference_date=REF_DATE),
            [],
        )
        self.assertEqual(
            run_restocking_action_funnel(self.db_path, reference_date=REF_DATE),
            [],
        )

        empty_funnel = run_inventory_lifecycle_funnel(self.db_path, reference_date=REF_DATE)
        self.assertEqual(len(empty_funnel), 4)
        for stage in empty_funnel:
            self.assertEqual(stage["item_count"], 0)
            self.assertEqual(stage["total_units"], 0)
            self.assertEqual(stage["step_conversion_pct"], 0.0)
            self.assertEqual(stage["overall_retention_pct"], 0.0)

        self._ingest_rows(
            [
                HEADER,
                ["MED-901", "Vitamins", "0", "2027-05-01", "out_of_stock"],
            ]
        )
        zero_cohort = run_expiry_cohort_retention(self.db_path, reference_date=date(2026, 12, 18))
        self.assertEqual(zero_cohort[0]["stock_retention_pct"], 0.0)
        self.assertEqual(zero_cohort[0]["item_retention_pct"], 0.0)

    def test_parameter_validation_and_error_handling(self) -> None:
        self._ingest_rows(LIFECYCLE_ROWS)

        with self.assertRaises(ValueError):
            run_expiry_cohort_retention(self.db_path, reference_date="18-12-2026")
        with self.assertRaises(ValueError):
            run_expiry_cohort_retention(self.db_path, reference_date=REF_DATE, expiry_window_days=-1)
        with self.assertRaises(ValueError):
            run_inventory_lifecycle_funnel(
                self.db_path, reference_date=REF_DATE, healthy_stock_threshold=True
            )
        with self.assertRaises(FileNotFoundError):
            run_inventory_lifecycle_funnel(self.base_path / "missing.db", reference_date=REF_DATE)

        bad_db = self.base_path / "bad.db"
        conn = sqlite3.connect(bad_db)
        try:
            with conn:
                conn.execute("CREATE TABLE unrelated (id INT);")
        finally:
            conn.close()

        with self.assertRaisesRegex(CategoryAnalyticsError, "missing or has an invalid schema"):
            run_restocking_action_funnel(bad_db, reference_date=REF_DATE)

    def test_tabular_formatter_and_cli_execution(self) -> None:
        self.assertEqual(format_tabular_report([]), "(no rows)")

        self._ingest_rows(LIFECYCLE_ROWS)
        funnel = run_inventory_lifecycle_funnel(self.db_path, reference_date=REF_DATE)
        table_text = format_tabular_report(funnel)
        self.assertIn("Catalogued Inventory", table_text)
        self.assertIn("step_conversion_pct", table_text)

        self.assertEqual(
            main(["--db", str(self.db_path), "--query", "restock", "--reference-date", REF_DATE]),
            0,
        )
        self.assertEqual(
            main(["--db", str(self.db_path), "--query", "funnel", "--reference-date", "bad-date"]),
            1,
        )

        script_path = Path(__file__).resolve().parent.parent / "lifecycle_analytics.py"
        result = subprocess.run(
            [
                sys.executable,
                str(script_path),
                "--db",
                str(self.db_path),
                "--query",
                "cohort",
                "--reference-date",
                REF_DATE,
                "--format",
                "json",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, msg=result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(len(payload), 4)
        self.assertEqual(payload[0]["cohort_month"], "2026-11")


if __name__ == "__main__":
    unittest.main()
