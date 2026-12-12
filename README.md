# ArogyaPharma Supply & Inventory Pipeline

**Team-epsilon** · Internectual Project Team · Sprint 2026-12-14 to 2026-12-18

## Client: ArogyaPharma Retail Chains

ArogyaPharma operates a massive network of retail pharmacies across urban and rural sectors. The central operations lead requires an automated system to process daily stock logs, identify supply chain bottlenecks, clean anomalous transaction records, and run advanced SQL analytics to forecast high-demand medicine categories without relying on external servers.

**Sprint goal:** Build an integrated data pipeline and validation engine to clean, analyze, and optimize inventory distribution across regional medicine hubs for ArogyaPharma.

## Team and parts

- **kaushik nitin lanjewar**: Core Inventory Data Structures & Integration Engine (integration owner this week)

- **Praveenya RV**: EDA & Inventory Data Cleansing Pipeline

- **Vignesh Aadepu**: Advanced SQL Analytics & Supply Chain Insights

## Contract between the parts

Repository Folder Structure:
- /inventory_service (Owned by kaushik)
- /eda_pipeline (Owned by Praveenya)
- /sql_analytics (Owned by Vignesh)

Interfaces:
- inventory_service exposes a Python module with function `process_inventory_logs(filepath)` returning a validated JSON string of stock records.
- eda_pipeline reads CSV exports and outputs `cleaned_inventory.csv` containing columns: [product_id, category, stock_level, expiry_date, status].
- sql_analytics consumes `cleaned_inventory.csv` to run advanced queries on inventory turnover and retention.

Shared Files Table:
| File | Produced by | Used by | Ready by Day | Sample Copy |
| cleaned_inventory.csv | eda_pipeline (Praveenya) | sql_analytics (Vignesh) | Day 3 | data/sample_cleaned.csv |

How to run:
Run each module locally via Python scripts or test suites specified in the respective folders.

## How we work

1. Create a branch named after your ticket key (for example `aiml-07-w5-02`). Never push directly to `main`.

2. Build your ticket in your part's folder. Commit often with clear messages.

3. Open a pull request into `main` and submit the PR link on your ticket in the Internectual workspace.

4. Review one teammate's pull request every week (comment and approve).

5. The integration owner merges approved pull requests, makes everything run together, updates this README with run steps and the live demo link.



_This repository is private during the sprint and becomes public afterwards so you can show it in your portfolio._