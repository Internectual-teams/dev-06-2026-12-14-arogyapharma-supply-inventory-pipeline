
## Acceptance Criteria

- [x] Created a MedicineBatch class with validation.
- [x] Added type hints to class attributes and methods.
- [x] Implemented InventoryManager for managing medicine batches.
- [x] Added batch lookup using batch ID.
- [x] Implemented category-based searching.
- [x] Implemented sorting by quantity, expiry date, and medicine name.
- [x] Added CSV inventory processing with error handling.
- [x] Added unit tests using pytest.
- [x] Covered edge cases such as empty inputs, duplicate IDs, and invalid data.
# DA-038-W2-04 – Write Comprehensive EDA Findings Note

## Project
ArogyaPharma Supply & Inventory Pipeline

## Objective
Analyze cleaned pharmacy inventory data and document findings about data quality, stock distributions, outliers and business recommendations.

## Files
- main.py – Performs exploratory data analysis.
- test_eda.py – Validates EDA metrics and report sections.
- cleaned_inventory.csv – Cleaned ArogyaPharma inventory dataset.
- eda_report.md – Professional EDA findings report.

## Analysis Performed
1. Dataset overview
2. Missing values and duplicate checks
3. Stock quantity distribution
4. Outlier detection using IQR
5. Regional stock distribution
6. Medicine category distribution
7. Supplier distribution
8. Business recommendations

## Key Findings
- Total records: 36
- Total columns: 9
- Missing values: 0
- Duplicate rows: 0
- Average stock: 85.53
- Outliers detected: 0
- Highest stock region: East
- Highest stock category: Pain Relief

## How to Run

Run the EDA program:

    py main.py

Run the validation tests:

    py test_eda.py

## Test Results
All 5 EDA validation tests passed successfully.
