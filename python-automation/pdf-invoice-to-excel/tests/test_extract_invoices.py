"""Unit tests for the PDF Invoice to Excel extractor."""

from __future__ import annotations

import sys
from pathlib import Path

from openpyxl import load_workbook

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from extract_invoices import extract_directory, write_invoices_excel  # noqa: E402
from generate_samples import SAMPLE_INVOICES, generate_sample_invoices  # noqa: E402


def test_generate_and_extract_invoices(tmp_path: Path) -> None:
    pdf_dir = tmp_path / "pdfs"
    xlsx_path = tmp_path / "out" / "invoices.xlsx"

    generated = generate_sample_invoices(pdf_dir)
    assert len(generated) == len(SAMPLE_INVOICES)

    records = extract_directory(pdf_dir)
    assert len(records) == 4
    assert records[0].invoice_number == "INV-2026-001"
    assert records[0].vendor == "Northstar Cloud Services LLC"
    assert len(records[0].items) == 3
    assert abs(records[0].total - 309.00) < 1e-6

    write_invoices_excel(records, xlsx_path)
    assert xlsx_path.exists()

    wb = load_workbook(xlsx_path, data_only=False)
    assert wb.sheetnames == ["Invoice Summary", "Line Items"]

    ws_summary = wb["Invoice Summary"]
    assert ws_summary["A1"].value == "Invoice Number"
    assert ws_summary["A2"].value == "INV-2026-001"
    assert ws_summary["E2"].number_format == "$#,##0.00"
    assert ws_summary["A6"].value == "TOTAL"
    assert ws_summary["E6"].value == "=SUM(E2:E5)"

    ws_items = wb["Line Items"]
    total_expected_items = sum(len(inv["items"]) for inv in SAMPLE_INVOICES)
    assert ws_items.max_row == total_expected_items + 2  # header + items + totals row
    assert ws_items.cell(row=ws_items.max_row, column=1).value == "TOTAL"
    assert ws_items.cell(row=ws_items.max_row, column=7).value == f"=SUM(G2:G{total_expected_items + 1})"


def test_empty_directory_returns_empty_list(tmp_path: Path) -> None:
    assert extract_directory(tmp_path) == []
