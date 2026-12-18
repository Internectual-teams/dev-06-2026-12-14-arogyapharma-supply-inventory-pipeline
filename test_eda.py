
import pandas as pd
from pathlib import Path


def test_eda():
    base_dir = Path(__file__).parent
    input_file = base_dir / "cleaned_inventory.csv"
    report_file = base_dir / "eda_report.md"

    # Test 1: Load the dataset
    df = pd.read_csv(input_file)

    assert len(df) == 36
    assert len(df.columns) == 9

    # Test 2: Check data quality
    assert df.isna().sum().sum() == 0
    assert df.duplicated().sum() == 0

    # Test 3: Check stock statistics
    assert round(df["stock_quantity"].mean(), 2) == 85.53
    assert df["stock_quantity"].median() == 83
    assert df["stock_quantity"].min() == 20
    assert df["stock_quantity"].max() == 167

    # Test 4: Check outlier count
    q1 = df["stock_quantity"].quantile(0.25)
    q3 = df["stock_quantity"].quantile(0.75)
    iqr = q3 - q1

    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr

    outliers = df[
        (df["stock_quantity"] < lower) |
        (df["stock_quantity"] > upper)
    ]

    assert len(outliers) == 0

    # Test 5: Check report sections
    assert report_file.exists()

    report = report_file.read_text(encoding="utf-8")

    required_sections = [
        "Data Quality Findings",
        "Stock Distribution Analysis",
        "Outlier Analysis",
        "Regional Stock Distribution",
        "Medicine Category Distribution",
        "Business Recommendations",
        "Conclusion"
    ]

    for section in required_sections:
        assert section in report

    print("All 5 EDA validation tests passed successfully!")


if __name__ == "__main__":
    test_eda()
