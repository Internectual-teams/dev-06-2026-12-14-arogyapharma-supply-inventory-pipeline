
import pandas as pd
from main import detect_outliers


# Test 1: Detect an unusually high stock quantity
def test_detect_outlier():
    df = pd.DataFrame({
        "stock_quantity": [10, 12, 11, 13, 12, 100]
    })

    result, stats = detect_outliers(df, "stock_quantity")

    assert result["is_outlier"].sum() == 1
    assert result.iloc[-1]["is_outlier"] == True


# Test 2: Uniform data should have no outliers
def test_uniform_data():
    df = pd.DataFrame({
        "stock_quantity": [20, 20, 20, 20, 20]
    })

    result, stats = detect_outliers(df, "stock_quantity")

    assert result["is_outlier"].sum() == 0
    assert stats["IQR"] == 0


# Test 3: Empty dataset should be handled
def test_empty_data():
    df = pd.DataFrame({
        "stock_quantity": []
    })

    result, stats = detect_outliers(df, "stock_quantity")

    assert len(result) == 0
    assert result["is_outlier"].sum() == 0
    assert stats["mean"] is None


# Test 4: Missing stock values should not be flagged
def test_missing_values():
    df = pd.DataFrame({
        "stock_quantity": [10, 12, None, 13, 12]
    })

    result, stats = detect_outliers(df, "stock_quantity")

    assert pd.isna(df["stock_quantity"].iloc[2])
    assert result["is_outlier"].iloc[2] == False


# Run all tests
if __name__ == "__main__":
    test_detect_outlier()
    test_uniform_data()
    test_empty_data()
    test_missing_values()

    print("All 4 outlier detection tests passed successfully!")
