"""Unit tests for the Excel Report Automation pipeline."""

from __future__ import annotations

import sys
from pathlib import Path

from openpyxl import load_workbook

PROJECT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from build_report import (  # noqa: E402
    build_excel_report,
    load_and_clean_csvs,
    normalize_header,
    parse_date,
)


def test_header_and_date_normalization() -> None:
    assert normalize_header("  Order Date ") == "date"
    assert normalize_header("TransactionID") == "order_id"
    assert normalize_header("units") == "quantity"
    assert normalize_header("unit_cost") == "unit_price"

    assert parse_date("2026-01-08") == "2026-01-08"
    assert parse_date("01/14/2026") == "2026-01-14"
    assert parse_date("11-Jan-2026") == "2026-01-11"
    assert parse_date("2026/03/28") == "2026-03-28"


def test_merge_deduplicate_and_build_workbook(tmp_path: Path) -> None:
    sample_dir = PROJECT_DIR / "sample_data"
    records, duplicates_removed, files_processed = load_and_clean_csvs(sample_dir)

    assert files_processed == 3
    assert duplicates_removed == 2
    assert len(records) == 12

    regions = {r.region for r in records}
    assert regions == {"North America", "Europe", "APAC"}

    categories = {r.category for r in records}
    assert categories == {"SaaS", "Consulting", "Automation", "Training"}

    output_xlsx = tmp_path / "sales_report.xlsx"
    build_excel_report(records, duplicates_removed, files_processed, output_xlsx)
    assert output_xlsx.exists()

    wb = load_workbook(output_xlsx, data_only=False)
    assert wb.sheetnames == ["Cleaned Data", "Summary"]

    ws_data = wb["Cleaned Data"]
    assert ws_data.max_row == 13  # header + 12 clean orders
    assert ws_data["I2"].number_format == "$#,##0.00"

    ws_sum = wb["Summary"]
    assert ws_sum["B4"].value == 12  # Clean Orders KPI
    assert ws_sum["B5"].value == 2   # Duplicates Removed KPI
    expected_revenue = round(sum(r.revenue for r in records), 2)
    assert abs(ws_sum["B7"].value - expected_revenue) < 1e-6
    assert len(ws_sum._charts) >= 1
