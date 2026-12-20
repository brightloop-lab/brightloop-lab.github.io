# PDF Invoice to Excel Extractor

## Problem
Finance teams, bookkeepers, and e-commerce operators often receive dozens or hundreds of vendor invoices as PDF attachments every month. Manually copying invoice numbers, dates, vendors, line items, and totals into spreadsheets is slow and error-prone.

## Solution
This Python CLI tool batch-processes a folder of PDF invoices using `pypdf` and exports a clean, accountant-ready Excel workbook (`.xlsx`) using `openpyxl`:
- **Invoice Summary** sheet with one row per invoice, item counts, currency-formatted totals, and a `=SUM(...)` totals row.
- **Line Items** sheet with every individual line item (description, quantity, unit price, line total) linked to its parent invoice.
- Styled headers, zebra row shading, auto-fitted column widths, frozen header rows, and Excel AutoFilter enabled.

## How to Run
From the repository root (with `.venv` activated or using `.\.venv\Scripts\python`):

```powershell
# 1. Generate sample PDF invoices (optional, sample_data/ already includes 4 PDFs)
.\.venv\Scripts\python portfolio/python-automation/pdf-invoice-to-excel/src/generate_samples.py `
  --output-dir portfolio/python-automation/pdf-invoice-to-excel/sample_data

# 2. Extract all PDFs into a formatted Excel workbook
.\.venv\Scripts\python portfolio/python-automation/pdf-invoice-to-excel/src/extract_invoices.py `
  --input-dir portfolio/python-automation/pdf-invoice-to-excel/sample_data `
  --output portfolio/python-automation/pdf-invoice-to-excel/sample_output/invoices_extracted.xlsx
```

## Sample Output
Running the extractor on the 4 sample PDFs produces `sample_output/invoices_extracted.xlsx`:

| Invoice Number | Invoice Date | Vendor | Line Items | Total Amount |
| :--- | :--- | :--- | ---: | ---: |
| INV-2026-001 | 2026-01-15 | Northstar Cloud Services LLC | 3 | $309.00 |
| INV-2026-002 | 2026-01-28 | PixelCraft Design Studio | 3 | $720.00 |
| INV-2026-003 | 2026-02-09 | Apex Office & Tech Supply | 3 | $503.98 |
| INV-2026-004 | 2026-02-22 | DataPulse Analytics Inc. | 2 | $195.00 |
| **TOTAL** | | | **11** | **$1,727.98** |
