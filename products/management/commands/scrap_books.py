import csv
import random
from urllib.parse import urljoin, urldefrag

import requests
from bs4 import BeautifulSoup
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


BASE_URL = "https://books.toscrape.com/"
CATEGORY_COUNT = 20
RATINGS = {"One", "Two", "Three", "Four", "Five"}
CSV_FIELDNAMES = [
    "title",
    "price",
    "availability",
    "rating",
    "product_url",
    "image_url",
    "category",
    "description",
    "upc",
    "product_type",
    "price_excl_tax",
    "price_incl_tax",
    "tax",
    "number_of_reviews",
]


def get_text(element, default=""):
    """Read text safely when an optional HTML element may be missing."""
    if element is None:
        return default
    text = element.get_text(" ", strip=True)
    return text.replace("\u2028", " ").replace("\u2029", " ").strip()


def get_attribute(element, name, default=""):
    """Read an attribute safely when its element or value may be missing."""
    if element is None:
        return default
    return element.get(name) or default


def fetch_soup(session, url):
    try:
        response = session.get(url, timeout=20)
        response.raise_for_status()
    except requests.RequestException as error:
        raise CommandError(f"Cannot fetch {url}: {error}") from error

    return BeautifulSoup(response.content, "html.parser")


def find_categories(soup):
    categories = []
    seen_urls = set()
    for link in soup.select(".side_categories ul.nav > li > ul li a"):
        name = get_text(link)
        href = get_attribute(link, "href")
        if not name or not href:
            continue
        url = urljoin(BASE_URL, href)
        if url not in seen_urls:
            categories.append({"name": name, "url": url})
            seen_urls.add(url)
    return categories


def parse_product(soup, product_url, category):
    title = get_text(soup.select_one(".product_main h1"))
    if not title:
        raise ValueError(f"Product title missing at {product_url}")

    table = {}
    for row in soup.select("table.table-striped tr"):
        heading = get_text(row.select_one("th"))
        value = get_text(row.select_one("td"))
        if heading:
            table[heading] = value

    rating_element = soup.select_one(".product_main .star-rating")
    rating_classes = get_attribute(rating_element, "class", [])
    rating = next((name for name in rating_classes if name in RATINGS), "")
    image_href = get_attribute(soup.select_one(".item.active img"), "src")
    availability = get_text(soup.select_one(".product_main .availability"))
    if not availability:
        availability = table.get("Availability", "")

    price = get_text(soup.select_one(".product_main .price_color"))
    required_values = {
        "price": price,
        "availability": availability,
        "rating": rating,
        "product_url": product_url,
        "category": category,
    }
    missing_fields = [name for name, value in required_values.items() if not value]
    if missing_fields:
        raise ValueError(
            f"Missing required fields at {product_url}: {', '.join(missing_fields)}"
        )

    return {
        "title": title,
        "price": price,
        "availability": availability,
        "rating": rating,
        "product_url": product_url,
        "image_url": urljoin(product_url, image_href) if image_href else "",
        "category": category,
        "description": get_text(soup.select_one("#product_description + p")),
        "upc": table.get("UPC", ""),
        "product_type": table.get("Product Type", ""),
        "price_excl_tax": table.get("Price (excl. tax)", ""),
        "price_incl_tax": table.get("Price (incl. tax)", ""),
        "tax": table.get("Tax", ""),
        "number_of_reviews": table.get("Number of reviews", ""),
    }


def scrape_books(session, category_count=CATEGORY_COUNT, progress=None):
    categories = find_categories(fetch_soup(session, BASE_URL))
    if len(categories) < category_count:
        raise ValueError(
            f"Need {category_count} categories, but found only {len(categories)}."
        )
    selected_categories = random.sample(categories, category_count)
    if progress is not None:
        progress(
            "Selected categories: "
            + ", ".join(category["name"] for category in selected_categories)
        )

    products = []
    seen_product_urls = set()
    seen_upcs = set()
    for category in selected_categories:
        page_url = category["url"]
        visited_pages = set()
        while page_url:
            if page_url in visited_pages:
                raise ValueError(f"Pagination loop detected at {page_url}")
            visited_pages.add(page_url)
            soup = fetch_soup(session, page_url)
            cards = soup.select(".product_pod")
            if not cards:
                raise ValueError(f"No product cards found at {page_url}")

            for card in cards:
                href = get_attribute(card.select_one("h3 a"), "href")
                if not href:
                    raise ValueError(f"Product link missing on {page_url}")
                product_url = urldefrag(urljoin(page_url, href))[0]
                if product_url in seen_product_urls:
                    continue

                product = parse_product(
                    fetch_soup(session, product_url), product_url, category["name"]
                )
                upc = product["upc"]
                seen_product_urls.add(product_url)
                if upc and upc in seen_upcs:
                    continue
                if upc:
                    seen_upcs.add(upc)
                products.append(product)

            next_link = soup.select_one(".pager .next a")
            next_href = get_attribute(next_link, "href")
            if next_link is not None and not next_href:
                raise ValueError(f"Next-page link has no URL on {page_url}")
            page_url = urljoin(page_url, next_href) if next_href else None
    return products


class Command(BaseCommand):
    help = "Scrape all books from 20 randomly selected categories and export CSV."

    def handle(self, *args, **options):
        csv_path = settings.BASE_DIR / "data" / "scrapy_data.csv"

        try:
            with requests.Session() as session:
                products = scrape_books(session, progress=self.stderr.write)
        except ValueError as error:
            raise CommandError(f"Scraping failed: {error}") from error

        try:
            csv_path.parent.mkdir(parents=True, exist_ok=True)
            with csv_path.open(mode="w", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(file, fieldnames=CSV_FIELDNAMES)
                writer.writeheader()
                writer.writerows(products)
        except (OSError, csv.Error, ValueError, UnicodeError) as error:
            raise CommandError(f"Cannot write CSV file {csv_path}: {error}") from error

        self.stdout.write(self.style.SUCCESS(
            f"Export completed: {len(products)} unique books saved to {csv_path}."
        ))
