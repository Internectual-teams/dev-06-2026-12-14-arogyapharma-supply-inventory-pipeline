# SD-063-W2-01 - Design Data Structures for Medicine Batches

> As a Software Developer, I want to define modular classes and dictionaries for tracking medicine batches so that the system can efficiently search and sort inventory records.

## Acceptance criteria
- [ ] Includes a well-structured Python module with classes and type hints
- [ ] Implements sorting and searching algorithms for batch lookups
- [ ] Contains unit tests covering edge cases like empty inputs or malformed types
- [ ] Code structure follows clean architecture principles

## Notes
Explain your approach, decisions and how to run the code here.

# DA-038-W2-03: Export Cleaned Dataset for Downstream Consumers

## Project
ArogyaPharma Supply & Inventory Pipeline

## Objective
Clean and standardize pharmacy inventory data and export it as a CSV file for downstream analytics.

## Files
- main.py – Inventory data cleaning pipeline.
- test_cleaning.py – Tests to validate the cleaned dataset.
- raw_inventory.csv – Original inventory dataset.
- cleaned_inventory.csv – Final cleaned dataset.

## Cleaning Steps
1. Load the raw inventory dataset.
2. Standardize column names.
3. Remove duplicate records.
4. Clean text values.
5. Convert dates and numeric columns.
6. Handle missing values using median and mode.
7. Validate the final dataset.
8. Export cleaned_inventory.csv.

## Validation Results
- Total records: 36
- Total columns: 9
- Duplicate rows: 0
- Missing values: 0
- Schema validation: PASSED
- All 6 tests passed.

## How to Run

Run the cleaning pipeline:

    py main.py

Run the tests:

    py test_cleaning.py

## Output
The final cleaned dataset is saved as cleaned_inventory.csv.
