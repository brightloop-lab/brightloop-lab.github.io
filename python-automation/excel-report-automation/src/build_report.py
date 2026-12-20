"""Merge messy sales CSV files into a clean, summarized Excel report with native charts."""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

HEADER_ALIASES: dict[str, str] = {
    "order id": "order_id",
    "order_id": "order_id",
    "transactionid": "order_id",
    "transaction_id": "order_id",
    "order date": "date",
    "date": "date",
    "sale_date": "date",
    "transaction_date": "date",
    "sales region": "region",
    "region": "region",
    "prod category": "category",
    "category": "category",
    "item name": "product",
    "product": "product",
    "qty": "quantity",
    "quantity": "quantity",
    "units": "quantity",
    "unit price": "unit_price",
    "price": "unit_price",
    "unit_cost": "unit_price",
}

DATE_FORMATS = (
    "%Y-%m-%d",
    "%m/%d/%Y",
    "%d-%b-%Y",
    "%Y/%m/%d",
    "%d/%m/%Y",
)

CANONICAL_TOKENS: dict[str, str] = {
    "apac": "APAC",
    "saas": "SaaS",
    "bi": "BI",
    "erp": "ERP",
    "uk": "UK",
    "us": "US",
    "eu": "EU",
}


@dataclass
class SalesRecord:
    order_id: str
    date: str
    month: str
    region: str
    category: str
    product: str
    quantity: int
    unit_price: float
    revenue: float
    source_file: str


def normalize_header(raw_header: str) -> str:
    key = " ".join(raw_header.strip().lower().split())
    return HEADER_ALIASES.get(key, key)


def normalize_text(raw: str) -> str:
    cleaned = " ".join(raw.strip().split())
    if not cleaned:
        return ""
    if cleaned.lower() in CANONICAL_TOKENS:
        return CANONICAL_TOKENS[cleaned.lower()]
    words = []
    for word in cleaned.split(" "):
        low = word.lower()
        if low in CANONICAL_TOKENS:
            words.append(CANONICAL_TOKENS[low])
        elif word.isupper() and len(word) <= 4:
            words.append(word)
        else:
            words.append(word.capitalize())
    return " ".join(words)


def parse_date(raw_date: str) -> str:
    cleaned = raw_date.strip()
    for fmt in DATE_FORMATS:
        try:
            dt = datetime.strptime(cleaned, fmt)
            return dt.strftime("%Y-%m-%d")
        except ValueError:
            continue
    raise ValueError(f"Unrecognized date format: {raw_date!r}")


def parse_money(raw_value: str) -> float:
    cleaned = raw_value.replace("$", "").replace(",", "").strip()
    return float(cleaned)


def load_and_clean_csvs(input_dir: Path) -> tuple[list[SalesRecord], int, int]:
    """Load all CSV files in input_dir, normalize fields, and remove duplicate orders.

    Returns (cleaned_records, duplicates_removed, files_processed).
    """
    csv_files = sorted(input_dir.glob("*.csv"))
    records: list[SalesRecord] = []
    seen_keys: set[tuple[str, str, str, int, float]] = set()
    duplicates_removed = 0

    for csv_path in csv_files:
        with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
            reader = csv.DictReader(fh)
            if not reader.fieldnames:
                continue
            field_map = {orig: normalize_header(orig) for orig in reader.fieldnames}

            for raw_row in reader:
                row = {field_map[k]: (v or "").strip() for k, v in raw_row.items() if k is not None}
                if not row.get("order_id"):
                    continue

                order_id = row["order_id"].upper()
                iso_date = parse_date(row["date"])
                month = iso_date[:7]
                region = normalize_text(row.get("region", ""))
                category = normalize_text(row.get("category", ""))
                product = " ".join(row.get("product", "").split())
                quantity = int(float(row.get("quantity", "0")))
                unit_price = parse_money(row.get("unit_price", "0"))
                revenue = round(quantity * unit_price, 2)

                dedup_key = (order_id, iso_date, product.lower(), quantity, unit_price)
                if dedup_key in seen_keys:
                    duplicates_removed += 1
                    continue
                seen_keys.add(dedup_key)

                records.append(
                    SalesRecord(
                        order_id=order_id,
                        date=iso_date,
                        month=month,
                        region=region,
                        category=category,
                        product=product,
                        quantity=quantity,
                        unit_price=unit_price,
                        revenue=revenue,
                        source_file=csv_path.name,
                    )
                )

    records.sort(key=lambda r: (r.date, r.order_id))
    return records, duplicates_removed, len(csv_files)


def _aggregate(records: list[SalesRecord], attr: str) -> list[tuple[str, int, int, float]]:
    buckets: dict[str, list[SalesRecord]] = defaultdict(list)
    for rec in records:
        buckets[getattr(rec, attr)].append(rec)

    summary = []
    for key, group in buckets.items():
        orders = len(group)
        units = sum(r.quantity for r in group)
        revenue = round(sum(r.revenue for r in group), 2)
        summary.append((key, orders, units, revenue))

    if attr == "month":
        summary.sort(key=lambda item: item[0])
    else:
        summary.sort(key=lambda item: item[3], reverse=True)
    return summary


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
        ws.column_dimensions[col_letter].width = min(max_len + 4, 42)


def build_excel_report(
    records: list[SalesRecord],
    duplicates_removed: int,
    files_processed: int,
    output_path: Path,
) -> Path:
    """Create a multi-sheet Excel report with Cleaned Data, Summary tables, and a BarChart."""
    wb = Workbook()

    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    sub_fill = PatternFill(start_color="2F5597", end_color="2F5597", fill_type="solid")
    zebra_fill = PatternFill(start_color="F2F6FA", end_color="F2F6FA", fill_type="solid")
    total_fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    title_font = Font(name="Calibri", size=14, bold=True, color="1F4E78")
    bold_font = Font(name="Calibri", size=11, bold=True)
    thin_side = Side(style="thin", color="D0D7DE")
    border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

    # Sheet 1: Cleaned Data
    ws_data = wb.active
    ws_data.title = "Cleaned Data"
    headers = [
        "Order ID",
        "Date",
        "Month",
        "Region",
        "Category",
        "Product",
        "Quantity",
        "Unit Price",
        "Revenue",
        "Source File",
    ]
    ws_data.append(headers)
    for col_idx in range(1, len(headers) + 1):
        cell = ws_data.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border

    for idx, rec in enumerate(records, start=2):
        ws_data.append(
            [
                rec.order_id,
                rec.date,
                rec.month,
                rec.region,
                rec.category,
                rec.product,
                rec.quantity,
                rec.unit_price,
                rec.revenue,
                rec.source_file,
            ]
        )
        for col_idx in range(1, len(headers) + 1):
            cell = ws_data.cell(row=idx, column=col_idx)
            cell.border = border
            if idx % 2 == 1:
                cell.fill = zebra_fill
        ws_data.cell(row=idx, column=7).alignment = Alignment(horizontal="right")
        ws_data.cell(row=idx, column=8).number_format = "$#,##0.00"
        ws_data.cell(row=idx, column=9).number_format = "$#,##0.00"

    ws_data.freeze_panes = "A2"
    ws_data.auto_filter.ref = f"A1:J{max(len(records) + 1, 1)}"
    _auto_fit_columns(ws_data)

    # Sheet 2: Summary
    ws_sum = wb.create_sheet(title="Summary")
    ws_sum["A1"] = "Sales Consolidation & Performance Summary"
    ws_sum["A1"].font = title_font

    total_revenue = round(sum(r.revenue for r in records), 2)
    total_units = sum(r.quantity for r in records)

    kpis = [
        ("Source Files Merged", files_processed, "0"),
        ("Clean Orders", len(records), "#,##0"),
        ("Duplicates Removed", duplicates_removed, "#,##0"),
        ("Total Units Sold", total_units, "#,##0"),
        ("Total Revenue", total_revenue, "$#,##0.00"),
    ]
    for offset, (label, val, num_fmt) in enumerate(kpis, start=3):
        ws_sum.cell(row=offset, column=1, value=label).font = bold_font
        val_cell = ws_sum.cell(row=offset, column=2, value=val)
        val_cell.number_format = num_fmt
        val_cell.alignment = Alignment(horizontal="right")

    def write_summary_table(
        start_row: int,
        section_title: str,
        col_label: str,
        rows_data: list[tuple[str, int, int, float]],
    ) -> tuple[int, int]:
        ws_sum.cell(row=start_row, column=1, value=section_title).font = bold_font
        header_row = start_row + 1
        table_headers = [col_label, "Orders", "Units Sold", "Revenue", "% Share"]
        for c_idx, text in enumerate(table_headers, start=1):
            cell = ws_sum.cell(row=header_row, column=c_idx, value=text)
            cell.fill = sub_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center")
            cell.border = border

        r_idx = header_row + 1
        for key, orders, units, rev in rows_data:
            share = (rev / total_revenue) if total_revenue else 0.0
            ws_sum.cell(row=r_idx, column=1, value=key).border = border
            ws_sum.cell(row=r_idx, column=2, value=orders).border = border
            ws_sum.cell(row=r_idx, column=3, value=units).border = border
            rev_cell = ws_sum.cell(row=r_idx, column=4, value=rev)
            rev_cell.number_format = "$#,##0.00"
            rev_cell.border = border
            share_cell = ws_sum.cell(row=r_idx, column=5, value=share)
            share_cell.number_format = "0.0%"
            share_cell.border = border
            r_idx += 1

        last_data_row = r_idx - 1
        ws_sum.cell(row=r_idx, column=1, value="TOTAL")
        if last_data_row >= header_row + 1:
            ws_sum.cell(row=r_idx, column=2, value=f"=SUM(B{header_row + 1}:B{last_data_row})")
            ws_sum.cell(row=r_idx, column=3, value=f"=SUM(C{header_row + 1}:C{last_data_row})")
            ws_sum.cell(row=r_idx, column=4, value=f"=SUM(D{header_row + 1}:D{last_data_row})")
            ws_sum.cell(row=r_idx, column=5, value=f"=SUM(E{header_row + 1}:E{last_data_row})")
        for c_idx in range(1, 6):
            cell = ws_sum.cell(row=r_idx, column=c_idx)
            cell.fill = total_fill
            cell.font = bold_font
            cell.border = border
        ws_sum.cell(row=r_idx, column=4).number_format = "$#,##0.00"
        ws_sum.cell(row=r_idx, column=5).number_format = "0.0%"
        return header_row, last_data_row

    cat_rows = _aggregate(records, "category")
    cat_header_row, cat_last_row = write_summary_table(9, "Revenue by Category", "Category", cat_rows)

    reg_start = cat_last_row + 3
    reg_rows = _aggregate(records, "region")
    _, reg_last_row = write_summary_table(reg_start, "Revenue by Region", "Region", reg_rows)

    month_start = reg_last_row + 3
    month_rows = _aggregate(records, "month")
    write_summary_table(month_start, "Revenue by Month", "Month", month_rows)

    # Native openpyxl BarChart for Revenue by Category
    if cat_last_row >= cat_header_row + 1:
        chart = BarChart()
        chart.type = "col"
        chart.style = 10
        chart.title = "Revenue by Category"
        chart.y_axis.title = "Revenue (USD)"
        chart.x_axis.title = "Category"
        chart.legend = None

        data_ref = Reference(ws_sum, min_col=4, min_row=cat_header_row, max_row=cat_last_row)
        cats_ref = Reference(ws_sum, min_col=1, min_row=cat_header_row + 1, max_row=cat_last_row)
        chart.add_data(data_ref, titles_from_data=True)
        chart.set_categories(cats_ref)
        chart.width = 16
        chart.height = 10
        ws_sum.add_chart(chart, "G3")

    _auto_fit_columns(ws_sum)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(output_path))
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Clean and merge messy CSV sales files into a formatted Excel report with charts."
    )
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=Path("sample_data"),
        help="Directory containing raw CSV sales exports.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("sample_output/sales_report.xlsx"),
        help="Output Excel (.xlsx) report path.",
    )
    args = parser.parse_args()

    records, duplicates_removed, files_processed = load_and_clean_csvs(args.input_dir)
    if not records:
        raise SystemExit(f"No valid sales rows found in {args.input_dir}")

    output_file = build_excel_report(records, duplicates_removed, files_processed, args.output)
    total_revenue = sum(r.revenue for r in records)
    print(
        f"Merged {files_processed} CSV files -> {len(records)} clean orders "
        f"({duplicates_removed} duplicates removed, Revenue: ${total_revenue:,.2f}) -> {output_file}"
    )


if __name__ == "__main__":
    main()
