# Automated Multi-CSV Sales Report Generator

## Problem
Operations and sales teams frequently export CSV files from multiple regional systems (CRM, Stripe, regional ERPs). Each export has different column names, mixed date formats (`MM/DD/YYYY`, `DD-Mon-YYYY`, `YYYY/MM/DD`), stray whitespace, currency symbols, and duplicate rows. Cleaning and summarizing these files manually in Excel every week wastes hours.

## Solution
This Python CLI script ingests an entire folder of messy CSV files and generates a clean, executive-ready Excel report (`.xlsx`) using `openpyxl` (pure Python, zero `pandas` dependency):
- **Automatic schema normalization**: Maps inconsistent header names (`Order Date`, `Sale_Date`, `TransactionID`, `Qty`, `unit_cost`) to a unified schema.
- **Data cleaning**: Normalizes mixed date formats to ISO `YYYY-MM-DD`, trims whitespace, standardizes region/category casing, parses currency strings, and removes duplicate rows.
- **Multi-sheet Excel output**:
  - `Cleaned Data`: Standardized, deduplicated transaction table with currency formatting and AutoFilter.
  - `Summary`: KPI overview, Revenue by Category, Revenue by Region, Revenue by Month (with `=SUM(...)` totals), plus a native Excel **Bar Chart** (`Revenue by Category`).

## How to Run
From the repository root (with `.venv` activated or using `.\.venv\Scripts\python`):

```powershell
.\.venv\Scripts\python portfolio/python-automation/excel-report-automation/src/build_report.py `
  --input-dir portfolio/python-automation/excel-report-automation/sample_data `
  --output portfolio/python-automation/excel-report-automation/sample_output/sales_report.xlsx
```

## Sample Output
Running the script on the 3 messy regional CSVs in `sample_data/` merges 14 raw rows into **12 clean orders** (2 duplicates removed) and generates `sample_output/sales_report.xlsx`:
- **Cleaned Data** sheet: 12 normalized transactions sorted by date.
- **Summary** sheet: KPI cards, 3 breakdown tables (Category, Region, Month), and an embedded native Excel Bar Chart.
