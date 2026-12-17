# DA-038-W2-02: Detect Outliers and Anomalies in Stock Quantities

## Project Overview
This project identifies unusual stock quantity values in the ArogyaPharma inventory dataset using the Interquartile Range (IQR) method.

## Dataset
- Input file: `client_inventory_export.csv`
- Total records: 36
- Total columns: 9
- Analysis column: `stock_quantity`

## Methodology
1. Loaded the cleaned inventory dataset using Pandas.
2. Calculated mean, median, Q1, Q3 and IQR.
3. Calculated lower and upper outlier boundaries using the IQR method.
4. Added an `is_outlier` column to flag unusual stock quantities.
5. Saved the results to `inventory_with_outliers.csv`.

## Results
- Mean: 85.53
- Median: 83
- Q1: 54.25
- Q3: 112
- IQR: 57.75
- Lower boundary: -32.375
- Upper boundary: 198.625
- Outliers detected: 0

No records were identified as outliers in the original dataset.

## Testing
Four tests were successfully completed:
1. Detection of an unusually high stock quantity.
2. Handling of uniform data.
3. Handling of an empty dataset.
4. Handling of missing stock values.

**Result: All 4 tests passed successfully.**

## Files
- `main.py` – Outlier detection implementation.
- `test_outliers.py` – Data integrity and edge-case tests.
- `client_inventory_export.csv` – Input inventory dataset.
- `inventory_with_outliers.csv` – Output dataset with outlier flags.
- `README.md` – Project documentation.

## Technologies Used
- Python
- Pandas
- IQR statistical method
