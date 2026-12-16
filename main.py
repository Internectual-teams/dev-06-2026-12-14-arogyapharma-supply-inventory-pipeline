
import pandas as pd
from pathlib import Path


# Get the current project folder
BASE_DIR = Path(__file__).parent

# Read the cleaned inventory dataset
input_file = BASE_DIR / "client_inventory_export.csv"
output_file = BASE_DIR / "inventory_with_outliers.csv"

df = pd.read_csv(input_file)


def detect_outliers(data, column):
    """
    Detect outliers using the IQR method.
    Handles empty data and uniform distributions.
    """

    if column not in data.columns:
        raise ValueError(f"Column '{column}' not found.")

    result = data.copy()
    values = pd.to_numeric(result[column], errors="coerce")

    valid_values = values.dropna()

    if valid_values.empty:
        result["is_outlier"] = False
        stats = {
            "mean": None,
            "median": None,
            "Q1": None,
            "Q3": None,
            "IQR": None,
            "lower_bound": None,
            "upper_bound": None
        }
        return result, stats

    # Calculate summary statistics
    mean_value = valid_values.mean()
    median_value = valid_values.median()
    q1 = valid_values.quantile(0.25)
    q3 = valid_values.quantile(0.75)
    iqr = q3 - q1

    # Calculate IQR boundaries
    lower_bound = q1 - (1.5 * iqr)
    upper_bound = q3 + (1.5 * iqr)

    # Flag outliers
    result["is_outlier"] = (
        (values < lower_bound) | (values > upper_bound)
    ).fillna(False)

    stats = {
        "mean": mean_value,
        "median": median_value,
        "Q1": q1,
        "Q3": q3,
        "IQR": iqr,
        "lower_bound": lower_bound,
        "upper_bound": upper_bound
    }

    return result, stats


# Run outlier detection on stock quantity
result, statistics = detect_outliers(df, "stock_quantity")

# Display summary statistics
print("\nINVENTORY STOCK SUMMARY")
print("-----------------------")

for name, value in statistics.items():
    print(f"{name}: {value}")

# Display detected outliers
outliers = result[result["is_outlier"]]

print("\nOUTLIER RECORDS")
print("---------------")
print(outliers[["transaction_id", "medicine", "stock_quantity"]])

print(f"\nTotal records: {len(result)}")
print(f"Outliers detected: {len(outliers)}")

# Save results
result.to_csv(output_file, index=False)

print(f"\nResults saved to: {output_file.name}")
