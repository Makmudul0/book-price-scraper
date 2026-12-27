"""Collect book title, price, rating and stock info into a csv file.

Works on books.toscrape.com which is a public practice site made for
scraping. Only the standard library is used.
"""

import argparse
import csv
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser

BASE = "https://books.toscrape.com/catalogue/page-{}.html"


class BookParser(HTMLParser):
    # picks the fields out of each product card on the page
    def __init__(self):
        super().__init__()
        self.books = []
        self.current = None
        self.capture = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = attrs.get("class", "")
        if tag == "article" and "product_pod" in classes:
            self.current = {"title": "", "price": "", "rating": "",
                            "availability": "", "url": ""}
        elif self.current is not None and tag == "a" and attrs.get("href"):
            # first link in the card is the book page
            if not self.current["url"]:
                self.current["url"] = attrs["href"]
                self.capture = "title"
        elif self.current is not None and tag == "p":
            if "star-rating" in classes:
                self.current["rating"] = classes.replace("star-rating", "").strip()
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
        if tag in ("a", "p"):
            self.capture = None
        if tag == "article" and self.current is not None:
            self.books.append(self.current)
            self.current = None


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
    for page in range(1, pages + 1):
        url = BASE.format(page)
        parser = BookParser()
        parser.feed(fetch(url))
        for book in parser.books:
            book["url"] = urllib.parse.urljoin(url, book["url"])
            books.append(book)
        print(f"page {page}: {len(parser.books)} books")
    return books


def main():
    ap = argparse.ArgumentParser(description="Scrape book prices to csv")
    ap.add_argument("--pages", type=int, default=3, help="how many pages to read")
    ap.add_argument("--out", default="books.csv", help="output csv file")
    args = ap.parse_args()

    try:
        books = scrape(args.pages)
    except Exception as err:
        print(f"could not fetch pages: {err}", file=sys.stderr)
        return 1

    with open(args.out, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["title", "price", "rating", "availability", "url"])
        writer.writeheader()
        writer.writerows(books)

    print(f"saved {len(books)} books to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
