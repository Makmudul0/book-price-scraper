# book-price-scraper

Small python script that collects book data from books.toscrape.com and saves it in a csv file. That site is a public practice site made for scraping so it is safe to test on.

Each row has title, price, rating, availability and url. Price is saved as a plain number and rating is saved as 1 to 5 so both columns are easy to sort and filter in a spreadsheet.

## How to run

```bash
python3 scrape_books.py --pages 3
```

This reads the first 3 pages and writes books.csv in the same folder.

Options:

- `--pages` how many pages to read, default is 3
- `--out` output file name, default is books.csv
- `--max-price` keep only books at or below this price
- `--min-rating` keep only books with at least this rating

Cheap and well rated books only:

```bash
python3 scrape_books.py --pages 5 --max-price 30 --min-rating 4 --out cheap_books.csv
```

## Notes

Only the python standard library is used so nothing needs to be installed. If a page fails to load the script retries a few times before giving up. Duplicate book urls are skipped. See sample_output.csv for one page of real output.
