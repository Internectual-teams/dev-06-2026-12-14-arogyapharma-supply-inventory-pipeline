"""SQL analytics for ArogyaPharma inventory."""

import csv
import os
import sqlite3


def run_sql_analytics(csv_path="cleaned_inventory.csv",
                      database_path="inventory.db"):

    if not os.path.exists(csv_path):
        raise FileNotFoundError(
            f"Cleaned inventory file not found: {csv_path}"
        )

    connection = sqlite3.connect(database_path)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS inventory (
                product_id TEXT PRIMARY KEY,
                category TEXT NOT NULL,
                stock_level INTEGER NOT NULL,
                expiry_date TEXT NOT NULL,
                status TEXT NOT NULL
            )
        """)

        with open(csv_path, "r", newline="", encoding="utf-8") as file:
            reader = csv.DictReader(file)

            required = {
                "product_id", "category", "stock_level",
                "expiry_date", "status"
            }

            if not required.issubset(reader.fieldnames or []):
                raise ValueError("CSV is missing required columns")

            cursor.execute("DELETE FROM inventory")

            for row in reader:
                try:
                    cursor.execute("""
                        INSERT INTO inventory
                        (product_id, category, stock_level, expiry_date, status)
                        VALUES (?, ?, ?, ?, ?)
                    """, (
                        row["product_id"],
                        row["category"],
                        int(row["stock_level"]),
                        row["expiry_date"],
                        row["status"]
                    ))
                except (ValueError, sqlite3.Error) as error:
                    raise ValueError(
                        f"Invalid CSV record: {error}"
                    ) from error

        connection.commit()

        cursor.execute("""
            SELECT category, SUM(stock_level), COUNT(*)
            FROM inventory
            GROUP BY category
            ORDER BY SUM(stock_level) DESC
        """)

        category_summary = cursor.fetchall()

        cursor.execute("""
            SELECT product_id, category, stock_level
            FROM inventory
            WHERE status IN ('low_stock', 'out_of_stock')
            ORDER BY stock_level ASC
        """)

        low_stock = cursor.fetchall()

        cursor.execute("""
            SELECT COUNT(*), COALESCE(SUM(stock_level), 0)
            FROM inventory
        """)

        overall_summary = cursor.fetchone()

        results = {
            "category_summary": category_summary,
            "low_stock_products": low_stock,
            "total_products": overall_summary[0],
            "total_stock": overall_summary[1]
        }

        print("SQL analytics completed.")
        print(results)

        return results

    finally:
        connection.close()


if __name__ == "__main__":
    run_sql_analytics()