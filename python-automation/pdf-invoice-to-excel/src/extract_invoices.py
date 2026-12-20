"""Extract structured invoice data from PDF files into a formatted Excel workbook."""

from __future__ import annotations

import argparse
import re
from dataclasses import dataclass
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from pypdf import PdfReader


@dataclass
class LineItem:
    description: str
    quantity: int
    unit_price: float
    amount: float


@dataclass
class InvoiceRecord:
    invoice_number: str
    invoice_date: str
    vendor: str
    items: list[LineItem]
    total: float
    source_file: str


def _parse_currency(raw: str) -> float:
    cleaned = raw.replace("$", "").replace(",", "").strip()
    return float(cleaned)


def parse_invoice_text(text: str, source_file: str) -> InvoiceRecord:
    """Parse structured fields and line items from extracted PDF text."""
    inv_num_match = re.search(r"Invoice\s*Number\s*:\s*(.+)", text, re.IGNORECASE)
    inv_date_match = re.search(r"Invoice\s*Date\s*:\s*(\d{4}-\d{2}-\d{2})", text, re.IGNORECASE)
    vendor_match = re.search(r"Vendor\s*:\s*(.+)", text, re.IGNORECASE)
    total_match = re.search(r"TOTAL\s*:\s*\$?([\d,]+\.\d{2})", text, re.IGNORECASE)

    invoice_number = inv_num_match.group(1).strip() if inv_num_match else Path(source_file).stem
    invoice_date = inv_date_match.group(1).strip() if inv_date_match else ""
    vendor = vendor_match.group(1).strip() if vendor_match else "Unknown Vendor"

    items: list[LineItem] = []
    item_pattern = re.compile(
        r"ITEM\s*:\s*(.+?)\s*\|\s*(\d+)\s*\|\s*\$?([\d,]+\.\d{2})\s*\|\s*\$?([\d,]+\.\d{2})"
    )
    for match in item_pattern.finditer(text):
        description = match.group(1).strip()
        quantity = int(match.group(2))
        unit_price = _parse_currency(match.group(3))
        amount = _parse_currency(match.group(4))
        items.append(
            LineItem(
                description=description,
                quantity=quantity,
                unit_price=unit_price,
                amount=amount,
            )
        )

    if total_match:
        total = _parse_currency(total_match.group(1))
    else:
        total = round(sum(item.amount for item in items), 2)

    return InvoiceRecord(
        invoice_number=invoice_number,
        invoice_date=invoice_date,
        vendor=vendor,
        items=items,
        total=total,
        source_file=source_file,
    )


def extract_invoice_pdf(pdf_path: Path) -> InvoiceRecord:
    """Read text from a PDF file and parse it into an InvoiceRecord."""
    reader = PdfReader(str(pdf_path))
    full_text = "\n".join((page.extract_text() or "") for page in reader.pages)
    return parse_invoice_text(full_text, source_file=pdf_path.name)


def extract_directory(input_dir: Path) -> list[InvoiceRecord]:
    """Extract all PDF invoices found in input_dir sorted by filename."""
    pdf_files = sorted(input_dir.glob("*.pdf"))
    return [extract_invoice_pdf(pdf_path) for pdf_path in pdf_files]


def _auto_fit_columns(ws) -> None:
    for col_idx in range(1, ws.max_column + 1):
        col_letter = get_column_letter(col_idx)
        max_len = 0
        for row_idx in range(1, ws.max_row + 1):
            val = ws.cell(row=row_idx, column=col_idx).value
            if val is None:
                continue
            text = str(val)
            if text.startswith("="):
                text = "$12,345.67"
            max_len = max(max_len, len(text))
        ws.column_dimensions[col_letter].width = min(max_len + 4, 48)


def write_invoices_excel(records: list[InvoiceRecord], output_path: Path) -> Path:
    """Write extracted invoices into a formatted two-sheet Excel workbook."""
    wb = Workbook()

    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    zebra_fill = PatternFill(start_color="F2F6FA", end_color="F2F6FA", fill_type="solid")
    total_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
    total_font = Font(name="Calibri", size=11, bold=True)
    thin_side = Side(style="thin", color="D0D7DE")
    cell_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

    # Sheet 1: Invoice Summary
    ws_summary = wb.active
    ws_summary.title = "Invoice Summary"
    summary_headers = [
        "Invoice Number",
        "Invoice Date",
        "Vendor",
        "Line Items",
        "Total Amount",
        "Source File",
    ]
    ws_summary.append(summary_headers)
    for col_idx in range(1, len(summary_headers) + 1):
        cell = ws_summary.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = cell_border

    for idx, rec in enumerate(records, start=2):
        ws_summary.append(
            [
                rec.invoice_number,
                rec.invoice_date,
                rec.vendor,
                len(rec.items),
                rec.total,
                rec.source_file,
            ]
        )
        for col_idx in range(1, len(summary_headers) + 1):
            cell = ws_summary.cell(row=idx, column=col_idx)
            cell.border = cell_border
            if idx % 2 == 1:
                cell.fill = zebra_fill
        ws_summary.cell(row=idx, column=4).alignment = Alignment(horizontal="right")
        ws_summary.cell(row=idx, column=5).number_format = "$#,##0.00"

    last_summary_row = len(records) + 1
    totals_row = last_summary_row + 1
    ws_summary.cell(row=totals_row, column=1, value="TOTAL")
    if records:
        ws_summary.cell(row=totals_row, column=4, value=f"=SUM(D2:D{last_summary_row})")
        ws_summary.cell(row=totals_row, column=5, value=f"=SUM(E2:E{last_summary_row})")
    else:
        ws_summary.cell(row=totals_row, column=4, value=0)
        ws_summary.cell(row=totals_row, column=5, value=0.0)

    for col_idx in range(1, len(summary_headers) + 1):
        cell = ws_summary.cell(row=totals_row, column=col_idx)
        cell.fill = total_fill
        cell.font = total_font
        cell.border = cell_border
    ws_summary.cell(row=totals_row, column=4).alignment = Alignment(horizontal="right")
    ws_summary.cell(row=totals_row, column=5).number_format = "$#,##0.00"
    ws_summary.freeze_panes = "A2"
    ws_summary.auto_filter.ref = f"A1:F{last_summary_row}"
    _auto_fit_columns(ws_summary)

    # Sheet 2: Line Items
    ws_items = wb.create_sheet(title="Line Items")
    item_headers = [
        "Invoice Number",
        "Invoice Date",
        "Vendor",
        "Description",
        "Quantity",
        "Unit Price",
        "Line Total",
    ]
    ws_items.append(item_headers)
    for col_idx in range(1, len(item_headers) + 1):
        cell = ws_items.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = cell_border

    row_idx = 2
    for rec in records:
        for item in rec.items:
            ws_items.append(
                [
                    rec.invoice_number,
                    rec.invoice_date,
                    rec.vendor,
                    item.description,
                    item.quantity,
                    item.unit_price,
                    item.amount,
                ]
            )
            for col_idx in range(1, len(item_headers) + 1):
                cell = ws_items.cell(row=row_idx, column=col_idx)
                cell.border = cell_border
                if row_idx % 2 == 1:
                    cell.fill = zebra_fill
            ws_items.cell(row=row_idx, column=5).alignment = Alignment(horizontal="right")
            ws_items.cell(row=row_idx, column=6).number_format = "$#,##0.00"
            ws_items.cell(row=row_idx, column=7).number_format = "$#,##0.00"
            row_idx += 1

    last_item_row = row_idx - 1
    ws_items.cell(row=row_idx, column=1, value="TOTAL")
    if last_item_row >= 2:
        ws_items.cell(row=row_idx, column=5, value=f"=SUM(E2:E{last_item_row})")
        ws_items.cell(row=row_idx, column=7, value=f"=SUM(G2:G{last_item_row})")
    else:
        ws_items.cell(row=row_idx, column=5, value=0)
        ws_items.cell(row=row_idx, column=7, value=0.0)

    for col_idx in range(1, len(item_headers) + 1):
        cell = ws_items.cell(row=row_idx, column=col_idx)
        cell.fill = total_fill
        cell.font = total_font
        cell.border = cell_border
    ws_items.cell(row=row_idx, column=5).alignment = Alignment(horizontal="right")
    ws_items.cell(row=row_idx, column=7).number_format = "$#,##0.00"
    ws_items.freeze_panes = "A2"
    ws_items.auto_filter.ref = f"A1:G{max(last_item_row, 1)}"
    _auto_fit_columns(ws_items)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(output_path))
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract invoice fields and line items from PDFs into an Excel workbook."
    )
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=Path("sample_data"),
        help="Directory containing invoice PDF files.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("sample_output/invoices_extracted.xlsx"),
        help="Output Excel (.xlsx) file path.",
    )
    args = parser.parse_args()

    records = extract_directory(args.input_dir)
    if not records:
        raise SystemExit(f"No PDF files found in {args.input_dir}")

    output_file = write_invoices_excel(records, args.output)
    grand_total = sum(r.total for r in records)
    print(f"Extracted {len(records)} invoices (Total: ${grand_total:,.2f}) -> {output_file}")


if __name__ == "__main__":
    main()
