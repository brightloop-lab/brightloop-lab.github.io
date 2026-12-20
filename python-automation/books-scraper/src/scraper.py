"""Polite, paginated web scraper for books.toscrape.com with CSV and Excel export."""

from __future__ import annotations

import argparse
import csv
import re
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

RATING_MAP: dict[str, int] = {
    "One": 1,
    "Two": 2,
    "Three": 3,
    "Four": 4,
    "Five": 5,
}

DEFAULT_HEADERS = {
    "User-Agent": "BrightloopLabs-PortfolioScraper/1.0 (+https://books.toscrape.com)"
}


@dataclass
class BookRecord:
    title: str
    price: float
    rating: int
    availability: str
    url: str


def _parse_price(raw_price: str) -> float:
    match = re.search(r"(\d+(?:\.\d+)?)", raw_price.replace(",", ""))
    if not match:
        return 0.0
    return float(match.group(1))


def parse_books_html(html: str, base_url: str) -> tuple[list[BookRecord], str | None]:
    """Parse book listings and optional next-page URL from a books.toscrape.com HTML page."""
    soup = BeautifulSoup(html, "html.parser")
    books: list[BookRecord] = []

    for article in soup.select("article.product_pod"):
        title_link = article.select_one("h3 a")
        if not title_link:
            continue
        title = (title_link.get("title") or title_link.get_text(strip=True)).strip()
        href = str(title_link.get("href") or "")
        book_url = urljoin(base_url, href)

        price_el = article.select_one("p.price_color")
        price = _parse_price(price_el.get_text(strip=True) if price_el else "0")

        rating_el = article.select_one("p.star-rating")
        rating = 0
        if rating_el:
            for cls in rating_el.get("class", []):
                if cls in RATING_MAP:
                    rating = RATING_MAP[cls]
                    break

        avail_el = article.select_one("p.instock.availability") or article.select_one("p.availability")
        availability = " ".join(avail_el.get_text().split()) if avail_el else "Unknown"

        books.append(
            BookRecord(
                title=title,
                price=price,
                rating=rating,
                availability=availability,
                url=book_url,
            )
        )

    next_link = soup.select_one("li.next a")
    next_url = urljoin(base_url, str(next_link["href"])) if next_link and next_link.get("href") else None
    return books, next_url


def scrape_books(
    start_url: str = "https://books.toscrape.com",
    max_pages: int = 2,
    delay: float = 1.0,
    timeout: float = 15.0,
) -> list[BookRecord]:
    """Fetch up to max_pages from books.toscrape.com with a polite delay between requests."""
    all_books: list[BookRecord] = []
    current_url: str | None = start_url
    session = requests.Session()
    session.headers.update(DEFAULT_HEADERS)

    for page_num in range(1, max_pages + 1):
        if not current_url:
            break
        response = session.get(current_url, timeout=timeout)
        response.raise_for_status()
        response.encoding = "utf-8"

        page_books, next_url = parse_books_html(response.text, base_url=current_url)
        all_books.extend(page_books)
        current_url = next_url

        if current_url and page_num < max_pages and delay > 0:
            time.sleep(delay)

    return all_books


def write_books_csv(books: list[BookRecord], output_path: Path) -> Path:
    """Export scraped books to a UTF-8 CSV file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["title", "price", "rating", "availability", "url"]
    with output_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        for book in books:
            writer.writerow(asdict(book))
    return output_path


def write_books_xlsx(books: list[BookRecord], output_path: Path) -> Path:
    """Export scraped books to a formatted Excel workbook."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Books Catalog"

    headers = ["Title", "Price (GBP)", "Rating (1-5)", "Availability", "URL"]
    ws.append(headers)

    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    zebra_fill = PatternFill(start_color="F2F6FA", end_color="F2F6FA", fill_type="solid")
    thin_side = Side(style="thin", color="D0D7DE")
    cell_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = cell_border

    for row_idx, book in enumerate(books, start=2):
        ws.append([book.title, book.price, book.rating, book.availability, book.url])
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=row_idx, column=col_idx)
            cell.border = cell_border
            if row_idx % 2 == 1:
                cell.fill = zebra_fill
        ws.cell(row=row_idx, column=2).number_format = "£#,##0.00"
        ws.cell(row=row_idx, column=3).alignment = Alignment(horizontal="center")

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:E{max(len(books) + 1, 1)}"

    for col_idx in range(1, ws.max_column + 1):
        col_letter = get_column_letter(col_idx)
        max_len = max(
            (len(str(ws.cell(row=r, column=col_idx).value or "")) for r in range(1, ws.max_row + 1)),
            default=10,
        )
        ws.column_dimensions[col_letter].width = min(max_len + 4, 60)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(output_path))
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Scrape book listings from books.toscrape.com (or a local HTML fixture)."
    )
    parser.add_argument(
        "--url",
        default="https://books.toscrape.com",
        help="Starting catalog URL (default: https://books.toscrape.com).",
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=1,
        help="Maximum number of pages to scrape (default: 1).",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=1.0,
        help="Polite delay in seconds between page requests (default: 1.0).",
    )
    parser.add_argument(
        "--input-html",
        type=Path,
        default=None,
        help="Optional local HTML file to parse instead of making HTTP requests.",
    )
    parser.add_argument(
        "--output-csv",
        type=Path,
        default=Path("sample_output/books.csv"),
        help="Output CSV path (pass empty string to skip).",
    )
    parser.add_argument(
        "--output-xlsx",
        type=Path,
        default=Path("sample_output/books.xlsx"),
        help="Output Excel path (pass empty string to skip).",
    )
    args = parser.parse_args()

    if args.input_html is not None:
        html = args.input_html.read_text(encoding="utf-8")
        books, _ = parse_books_html(html, base_url=args.url)
    else:
        books = scrape_books(
            start_url=args.url,
            max_pages=args.max_pages,
            delay=args.delay,
        )

    outputs: list[str] = []
    if args.output_csv and str(args.output_csv).strip():
        write_books_csv(books, args.output_csv)
        outputs.append(str(args.output_csv))
    if args.output_xlsx and str(args.output_xlsx).strip():
        write_books_xlsx(books, args.output_xlsx)
        outputs.append(str(args.output_xlsx))

    print(f"Scraped {len(books)} books -> {', '.join(outputs)}")


if __name__ == "__main__":
    main()
