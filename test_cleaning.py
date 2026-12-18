
import pandas as pd
from main import clean_inventory, validate_inventory, INPUT_FILE, OUTPUT_FILE


def test_cleaning():
    # Run the cleaning process
    cleaned_df = clean_inventory(INPUT_FILE)

    # Test 1: Check the required column names and order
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
    assert list(cleaned_df.columns) == expected_columns

    # Test 2: Check duplicate rows
    assert cleaned_df.duplicated().sum() == 0

    # Test 3: Check missing values
    assert cleaned_df.isna().sum().sum() == 0

    # Test 4: Check unique transaction IDs
    assert cleaned_df["transaction_id"].is_unique

    # Test 5: Check the exported CSV
    exported_df = pd.read_csv(OUTPUT_FILE)

    assert list(exported_df.columns) == expected_columns
    assert len(exported_df) == len(cleaned_df)
    assert exported_df["date"].notna().all()

    # Test 6: Validate the cleaned dataset
    assert validate_inventory(cleaned_df) is True

    print("All 6 inventory cleaning tests passed successfully!")


if __name__ == "__main__":
    test_cleaning()
