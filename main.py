
"""DA-038-W2-04: Write Comprehensive EDA Findings Note"""

import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).parent
INPUT_FILE = BASE_DIR / "cleaned_inventory.csv"


def perform_eda():
    # Load the cleaned inventory dataset
    df = pd.read_csv(INPUT_FILE, parse_dates=["date"])

    print("AROGYAPHARMA - EDA FINDINGS")
    print("--------------------------")

    # Basic dataset information
    print("\n1. DATA OVERVIEW")
    print("Total records:", len(df))
    print("Total columns:", len(df.columns))

    # Data quality
    print("\n2. DATA QUALITY")
    print("Missing values:", df.isna().sum().sum())
    print("Duplicate rows:", df.duplicated().sum())

    # Numeric distribution
    print("\n3. STOCK DISTRIBUTION")
    print("Average stock:", round(df["stock_quantity"].mean(), 2))
    print("Median stock:", df["stock_quantity"].median())
    print("Minimum stock:", df["stock_quantity"].min())
    print("Maximum stock:", df["stock_quantity"].max())

    # Outlier detection using IQR
    q1 = df["stock_quantity"].quantile(0.25)
    q3 = df["stock_quantity"].quantile(0.75)
    iqr = q3 - q1

    lower_bound = q1 - 1.5 * iqr
    upper_bound = q3 + 1.5 * iqr

    outliers = df[
        (df["stock_quantity"] < lower_bound) |
        (df["stock_quantity"] > upper_bound)
    ]

    print("\n4. OUTLIER ANALYSIS")
    print("Q1:", q1)
    print("Q3:", q3)
    print("IQR:", iqr)
    print("Lower bound:", lower_bound)
    print("Upper bound:", upper_bound)
    print("Outliers detected:", len(outliers))

    # Region distribution
    print("\n5. REGIONAL DISTRIBUTION")
    print(df.groupby("region")["stock_quantity"].sum())

    # Medicine category distribution
    print("\n6. CATEGORY DISTRIBUTION")
    print(df.groupby("category")["stock_quantity"].sum())

    # Supplier distribution
    print("\n7. SUPPLIER DISTRIBUTION")
    print(df["supplier"].value_counts())

    print("\nEDA ANALYSIS COMPLETED SUCCESSFULLY!")


if __name__ == "__main__":
    perform_eda()
