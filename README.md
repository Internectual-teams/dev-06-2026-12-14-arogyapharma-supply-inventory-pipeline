# ArogyaPharma Supply & Inventory Pipeline

## Ticket: DA-038-W2-01

### EDA & Inventory Data Cleansing Pipeline

## Project Overview
This project creates a sample pharmacy inventory dataset and handles missing values and duplicate records using Python and Pandas.

## Files Created
- `main.py` – Generates raw inventory data and performs data cleaning.
- `raw_inventory.csv` – Contains 40 raw inventory records with missing values and duplicates.
- `client_inventory_export.csv` – Contains the cleaned inventory data.
- `test_inventory.py` – Contains 8 data integrity test assertions.

## Data Cleaning Process
1. Generated 36 sample pharmacy inventory records.
2. Introduced deliberate missing values.
3. Added 4 duplicate records.
4. Identified missing values using `isnull().sum()`.
5. Detected duplicate records using `duplicated()`.
6. Removed duplicates using `drop_duplicates()`.
7. Filled missing numerical values using the median.
8. Filled missing text and date values using the mode.
9. Exported the cleaned dataset as `client_inventory_export.csv`.

## Test Results
All 8 data integrity tests passed.

- Raw records: 40
- Duplicate records detected: 4
- Cleaned records: 36
- Missing values after cleaning: 0
- Duplicate records after cleaning: 0

## Tools Used
- Python
- Pandas
- CSV
- Data Cleaning
- Data Validation

## How to Run
```bash
python main.py
python test_inventory.py
```