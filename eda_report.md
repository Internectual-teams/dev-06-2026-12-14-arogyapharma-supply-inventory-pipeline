
# ArogyaPharma – Exploratory Data Analysis Report

## 1. Project Overview

**Project:** ArogyaPharma Supply & Inventory Pipeline  
**Team:** Team-epsilon  
**Task:** DA-038-W2-04 – Write Comprehensive EDA Findings Note  
**Part:** EDA & Inventory Data Cleansing Pipeline

This report summarizes the data quality, stock distribution, outlier analysis and business recommendations for ArogyaPharma's pharmacy inventory.

## 2. Data Quality Findings

The cleaned inventory dataset contains 36 records and 9 columns.

- Total records: 36
- Total columns: 9
- Missing values: 0
- Duplicate rows: 0

Missing numeric values were treated using median imputation, while missing text and date values were treated using mode imputation during the cleaning process.

The final dataset contains no missing values or duplicate records.

## 3. Stock Distribution Analysis

The stock quantity statistics are:

| Metric | Value |
|---|---:|
| Average stock | 85.53 |
| Median stock | 83 |
| Minimum stock | 20 |
| Maximum stock | 167 |

The average and median stock quantities are relatively close, indicating that the overall stock distribution is reasonably balanced.

## 4. Outlier Analysis

The Interquartile Range (IQR) method was used to identify unusual stock quantities.

- Q1: 54.25
- Q3: 112.00
- IQR: 57.75
- Lower bound: -32.375
- Upper bound: 198.625
- Outliers detected: 0

No stock quantity values were identified as outliers using the 1.5 × IQR method.

## 5. Regional Stock Distribution

| Region | Total Stock |
|---|---:|
| East | 860 |
| South | 801 |
| North | 738 |
| West | 680 |

The East region has the highest total stock quantity, while the West region has the lowest.

Regional stock levels should be monitored to identify possible distribution imbalances.

## 6. Medicine Category Distribution

| Category | Total Stock |
|---|---:|
| Pain Relief | 1515 |
| Antibiotics | 801 |
| Allergy | 763 |

Pain Relief medicines account for the highest stock quantity, followed by Antibiotics and Allergy medicines.

## 7. Supplier Distribution

| Supplier | Records |
|---|---:|
| MedLife | 10 |
| PharmaPlus | 9 |
| MediSource | 9 |
| HealthCare Ltd | 8 |

MedLife has the highest number of inventory records in the dataset.

## 8. Business Recommendations

1. Monitor stock levels across all four regions to identify possible shortages.
2. Review Pain Relief inventory regularly because it has the highest stock quantity.
3. Monitor lower-stock categories such as Allergy medicines to avoid potential shortages.
4. Continue regular data cleaning and validation to maintain data quality.
5. Review supplier performance and delivery consistency to improve supply chain operations.

## 9. Conclusion

The EDA confirms that the cleaned ArogyaPharma dataset contains 36 records with no missing values or duplicate rows.

No outliers were detected using the IQR method. Pain Relief medicines have the highest total stock quantity, and the East region has the highest regional stock.

These findings can support better inventory monitoring, regional distribution planning and supply chain decisions.
