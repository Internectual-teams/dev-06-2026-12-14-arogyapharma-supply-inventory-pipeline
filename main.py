
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).parent

INPUT_FILE = BASE_DIR / "raw_inventory.csv"
OUTPUT_FILE = BASE_DIR / "cleaned_inventory.csv"


def clean_inventory(input_file):
    # Load the raw inventory data
    df = pd.read_csv(input_file)

    # Standardize column names
    df.columns = (
        df.columns.str.strip()
        .str.lower()
        .str.replace(" ", "_")
    )

    # Remove completely duplicated rows
    df = df.drop_duplicates().copy()

    # Clean text columns
    text_columns = [
        "transaction_id",
        "region",
        "medicine",
        "category",
        "supplier"
    ]

    for column in text_columns:
        df[column] = df[column].astype("string").str.strip()

    # Convert date column
    df["date"] = pd.to_datetime(df["date"], errors="coerce")

    # Convert numeric columns
    numeric_columns = [
        "stock_quantity",
        "reorder_level",
        "unit_cost_inr"
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    # Handle missing numeric values using median
    for column in numeric_columns:
        if df[column].isna().any():
            median_value = df[column].median()
            if pd.notna(median_value):
                df[column] = df[column].fillna(median_value)

    # Handle missing text and date values using mode
    for column in ["date"] + text_columns:
        if df[column].isna().any():
            mode_values = df[column].mode()
            if not mode_values.empty:
                df[column] = df[column].fillna(mode_values.iloc[0])

    # Return cleaned dataset
    return df


def validate_inventory(df):
    expected_columns = [
        "transaction_id",
        "date",
        "region",
        "medicine",
        "category",
        "stock_quantity",
        "reorder_level",
        "unit_cost_inr",
        "supplier"
    ]

    assert list(df.columns) == expected_columns
    assert not df.duplicated().any()
    assert df.isna().sum().sum() == 0
    assert df["transaction_id"].is_unique

    return True


if __name__ == "__main__":
    cleaned_df = clean_inventory(INPUT_FILE)

    validate_inventory(cleaned_df)

    cleaned_df.to_csv(OUTPUT_FILE, index=False, date_format="%Y-%m-%d")

    print("INVENTORY CLEANING COMPLETED")
    print("---------------------------")
    print("Total records:", len(cleaned_df))
    print("Total columns:", len(cleaned_df.columns))
    print("Duplicate rows:", cleaned_df.duplicated().sum())
    print("Missing values:", cleaned_df.isna().sum().sum())
    print("Schema validation: PASSED")
    print("Output saved as:", OUTPUT_FILE.name)
