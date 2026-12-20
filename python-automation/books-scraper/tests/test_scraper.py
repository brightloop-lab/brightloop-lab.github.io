"""Offline unit tests for the Books to Scrape catalog scraper (no network access)."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

from openpyxl import load_workbook

PROJECT_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from scraper import parse_books_html, write_books_csv, write_books_xlsx  # noqa: E402


def test_parse_books_fixture() -> None:
    fixture_path = PROJECT_DIR / "sample_data" / "books_page1.html"
    html = fixture_path.read_text(encoding="utf-8")

    books, next_url = parse_books_html(html, base_url="https://books.toscrape.com/")
    assert len(books) == 6
    assert next_url == "https://books.toscrape.com/catalogue/page-2.html"

    first = books[0]
    assert first.title == "A Light in the Attic"
    assert abs(first.price - 51.77) < 1e-6
    assert first.rating == 3
    assert first.availability == "In stock"
    assert first.url == "https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"

    sapiens = books[3]
    assert sapiens.title == "Sapiens: A Brief History of Humankind"
    assert sapiens.rating == 5
    assert abs(sapiens.price - 54.23) < 1e-6


def test_export_csv_and_xlsx(tmp_path: Path) -> None:
    fixture_path = PROJECT_DIR / "sample_data" / "books_page1.html"
    books, _ = parse_books_html(
        fixture_path.read_text(encoding="utf-8"),
        base_url="https://books.toscrape.com/",
    )

    csv_path = tmp_path / "books.csv"
    xlsx_path = tmp_path / "books.xlsx"
    write_books_csv(books, csv_path)
    write_books_xlsx(books, xlsx_path)

    with csv_path.open("r", encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    assert len(rows) == 6
    assert rows[0]["title"] == "A Light in the Attic"
    assert rows[0]["price"] == "51.77"

    wb = load_workbook(xlsx_path)
    ws = wb["Books Catalog"]
    assert ws.max_row == 7  # header + 6 books
    assert ws["A2"].value == "A Light in the Attic"
    assert ws["B2"].number_format == "£#,##0.00"
