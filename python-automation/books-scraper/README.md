# Paginated E-Commerce Catalog Scraper (`books.toscrape.com`)

## Problem
E-commerce sellers, market researchers, and pricing analysts regularly need up-to-date product catalogs (titles, prices, ratings, stock status, and direct links) from public web directories. Copying items page by page manually does not scale.

## Solution
This Python CLI scraper uses `requests` and `BeautifulSoup` to ethically extract paginated product listings from [books.toscrape.com](https://books.toscrape.com) (a public sandbox designed for scraping practice):
- Follows pagination automatically up to `--max-pages`.
- Enforces a configurable polite delay (`--delay`) between requests and sends an identifiable `User-Agent`.
- Exports clean **CSV** and formatted **Excel (`.xlsx`)** files with `title`, `price`, `rating`, `availability`, and absolute `url`.
- Supports `--input-html` for deterministic offline parsing and automated testing without hitting live servers.

## How to Run
From the repository root (with `.venv` activated or using `.\.venv\Scripts\python`):

```powershell
# Live scrape (first page only, polite 1s delay)
.\.venv\Scripts\python portfolio/python-automation/books-scraper/src/scraper.py `
  --max-pages 1 `
  --delay 1.0 `
  --output-csv portfolio/python-automation/books-scraper/sample_output/books.csv `
  --output-xlsx portfolio/python-automation/books-scraper/sample_output/books.xlsx

# Offline mode using the saved HTML fixture
.\.venv\Scripts\python portfolio/python-automation/books-scraper/src/scraper.py `
  --input-html portfolio/python-automation/books-scraper/sample_data/books_page1.html `
  --output-csv portfolio/python-automation/books-scraper/sample_output/books.csv `
  --output-xlsx portfolio/python-automation/books-scraper/sample_output/books.xlsx
```

## Sample Output
Outputs `sample_output/books.csv` and `sample_output/books.xlsx`:

| Title | Price (GBP) | Rating (1-5) | Availability | URL |
| :--- | ---: | :---: | :--- | :--- |
| A Light in the Attic | £51.77 | 3 | In stock | https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html |
| Tipping the Velvet | £53.74 | 1 | In stock | https://books.toscrape.com/catalogue/tipping-the-velvet_999/index.html |
| Sharp Objects | £47.82 | 4 | In stock | https://books.toscrape.com/catalogue/sharp-objects_997/index.html |
