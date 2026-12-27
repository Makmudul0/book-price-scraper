"""Collect book title, price, rating and stock info into a csv file.

Works on books.toscrape.com which is a public practice site made for
scraping. Only the standard library is used.
"""

import argparse
import csv
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

BASE = "https://books.toscrape.com/catalogue/page-{}.html"
RATING_WORDS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


class BookParser(HTMLParser):
    # picks the fields out of each product card on the page
    def __init__(self):
        super().__init__()
        self.books = []
        self.current = None
        self.capture = None
        self.in_heading = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = attrs.get("class", "")
        if tag == "article" and "product_pod" in classes:
            self.current = {"title": "", "price": "", "rating": "",
                            "availability": "", "url": ""}
        elif self.current is None:
            return
        elif tag == "h3":
            self.in_heading = True
        elif tag == "a" and self.in_heading and attrs.get("href"):
            # heading link holds the full title, card text is cut short
            self.current["url"] = attrs["href"]
            self.current["title"] = attrs.get("title", "").strip()
        elif tag == "p":
            if "star-rating" in classes:
                word = classes.replace("star-rating", "").strip()
                self.current["rating"] = RATING_WORDS.get(word, "")
            elif "price_color" in classes:
                self.capture = "price"
            elif "availability" in classes:
                self.capture = "availability"

    def handle_data(self, data):
        if self.current is not None and self.capture:
            text = data.strip()
            if text:
                self.current[self.capture] += text

    def handle_endtag(self, tag):
        if tag == "p":
            self.capture = None
        elif tag == "h3":
            self.in_heading = False
        elif tag == "article" and self.current is not None:
            self.books.append(self.current)
            self.current = None


def clean_price(text):
    # price comes like a pound sign plus number, keep only the number
    # so the csv column can be used for sums and sorting
    match = re.search(r"[\d.]+", text.replace(",", ""))
    return float(match.group()) if match else ""


def fetch(url, tries=3):
    # small retry because the connection drops sometimes
    last = None
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                return resp.read().decode("utf-8", errors="replace")
        except (urllib.error.URLError, TimeoutError) as err:
            last = err
            time.sleep(2 * (attempt + 1))
    raise last


def scrape(pages):
    books = []
    seen = set()
    for page in range(1, pages + 1):
        url = BASE.format(page)
        parser = BookParser()
        parser.feed(fetch(url))
        kept = 0
        for book in parser.books:
            book["url"] = urllib.parse.urljoin(url, book["url"])
            if book["url"] in seen:
                continue
            seen.add(book["url"])
            book["price"] = clean_price(book["price"])
            books.append(book)
            kept += 1
        print(f"page {page}: {kept} books")
    return books


def main():
    ap = argparse.ArgumentParser(description="Scrape book prices to csv")
    ap.add_argument("--pages", type=int, default=3, help="how many pages to read")
    ap.add_argument("--out", default="books.csv", help="output csv file")
    ap.add_argument("--max-price", type=float, help="keep books at or below this price")
    ap.add_argument("--min-rating", type=int, choices=range(1, 6),
                    help="keep books with at least this rating")
    args = ap.parse_args()

    try:
        books = scrape(args.pages)
    except Exception as err:
        print(f"could not fetch pages: {err}", file=sys.stderr)
        return 1

    if args.max_price is not None:
        books = [b for b in books if b["price"] != "" and b["price"] <= args.max_price]
    if args.min_rating is not None:
        books = [b for b in books if b["rating"] != "" and b["rating"] >= args.min_rating]

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["title", "price", "rating", "availability", "url"])
        writer.writeheader()
        writer.writerows(books)

    print(f"saved {len(books)} books to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
