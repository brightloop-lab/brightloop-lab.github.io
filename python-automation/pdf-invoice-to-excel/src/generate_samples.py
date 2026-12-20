"""Generate realistic sample PDF invoices using fpdf2 for demonstration and testing."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Any

from fpdf import FPDF


SAMPLE_INVOICES: list[dict[str, Any]] = [
    {
        "invoice_number": "INV-2026-001",
        "invoice_date": "2026-01-15",
        "vendor": "Northstar Cloud Services LLC",
        "client": "Brightloop Labs",
        "items": [
            {"description": "Managed PostgreSQL Hosting (Jan)", "qty": 1, "unit_price": 149.00},
            {"description": "Automated Daily Backups (500 GB)", "qty": 2, "unit_price": 35.50},
            {"description": "SSL Wildcard Certificate Renewal", "qty": 1, "unit_price": 89.00},
        ],
    },
    {
        "invoice_number": "INV-2026-002",
        "invoice_date": "2026-01-28",
        "vendor": "PixelCraft Design Studio",
        "client": "Brightloop Labs",
        "items": [
            {"description": "Landing Page UI Mockups", "qty": 1, "unit_price": 450.00},
            {"description": "Custom SVG Icon Pack (24 icons)", "qty": 1, "unit_price": 120.00},
            {"description": "Brand Style Guide Revision", "qty": 2, "unit_price": 75.00},
        ],
    },
    {
        "invoice_number": "INV-2026-003",
        "invoice_date": "2026-02-09",
        "vendor": "Apex Office & Tech Supply",
        "client": "Brightloop Labs",
        "items": [
            {"description": "Ergonomic USB-C Docking Station", "qty": 2, "unit_price": 129.99},
            {"description": "Mechanical Keyboard (Low Profile)", "qty": 1, "unit_price": 115.00},
            {"description": "27-inch Monitor Arm Mount", "qty": 2, "unit_price": 64.50},
        ],
    },
    {
        "invoice_number": "INV-2026-004",
        "invoice_date": "2026-02-22",
        "vendor": "DataPulse Analytics Inc.",
        "client": "Brightloop Labs",
        "items": [
            {"description": "API Enrichment Credits (10,000 calls)", "qty": 3, "unit_price": 45.00},
            {"description": "Webhook Monitoring Add-on", "qty": 1, "unit_price": 60.00},
        ],
    },
]


def create_invoice_pdf(invoice: dict[str, Any], output_path: Path) -> Path:
    """Render a single structured invoice dictionary into a clean PDF file."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Header
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 10, "INVOICE", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    pdf.set_font("Helvetica", "", 11)
    pdf.cell(0, 7, f"Vendor: {invoice['vendor']}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 7, f"Bill To: {invoice['client']}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 7, f"Invoice Number: {invoice['invoice_number']}", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 7, f"Invoice Date: {invoice['invoice_date']}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6)

    # Line items header
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 8, "LINE ITEMS", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Courier", "", 9.5)
    pdf.cell(0, 6, "Description | Qty | Unit Price | Amount", new_x="LMARGIN", new_y="NEXT")
    pdf.cell(0, 4, "-" * 72, new_x="LMARGIN", new_y="NEXT")

    total = 0.0
    for item in invoice["items"]:
        line_total = round(item["qty"] * item["unit_price"], 2)
        total += line_total
        line = (
            f"ITEM: {item['description']} | {item['qty']} | "
            f"${item['unit_price']:,.2f} | ${line_total:,.2f}"
        )
        pdf.cell(0, 7, line, new_x="LMARGIN", new_y="NEXT")

    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 8, f"TOTAL: ${total:,.2f}", new_x="LMARGIN", new_y="NEXT")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(output_path))
    return output_path


def generate_sample_invoices(output_dir: Path) -> list[Path]:
    """Generate all sample invoice PDFs into output_dir."""
    output_dir.mkdir(parents=True, exist_ok=True)
    created: list[Path] = []
    for invoice in SAMPLE_INVOICES:
        file_path = output_dir / f"{invoice['invoice_number']}.pdf"
        created.append(create_invoice_pdf(invoice, file_path))
    return created


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate sample invoice PDFs.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("sample_data"),
        help="Directory where sample PDF invoices will be saved.",
    )
    args = parser.parse_args()
    files = generate_sample_invoices(args.output_dir)
    print(f"Generated {len(files)} sample invoice PDFs in {args.output_dir}:")
    for path in files:
        print(f"  - {path.name}")


if __name__ == "__main__":
    main()
