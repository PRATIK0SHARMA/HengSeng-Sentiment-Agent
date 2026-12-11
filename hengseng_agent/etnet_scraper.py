
import csv
import json
import re
import time

from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse, parse_qs
from zoneinfo import ZoneInfo

import requests
from bs4 import BeautifulSoup


# =========================================================
# CONFIGURATION
# =========================================================

BASE_URL = "https://funds.etnet.com.hk/www/eng/stocks/realtime/"
ASSETS_FILE = Path("config/assets.csv")
OUTPUT_DIR = Path("data/raw/news")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

HK_TZ = ZoneInfo("Asia/Hong_Kong")
UTC = timezone.utc

LOOKBACK_DAYS = 10
MAX_PAGES_PER_CATEGORY = 10
REQUEST_DELAY = 0.4

CATEGORIES = [
    "research",
    "result",
    "sdi",
    "corporate",
    "related",
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
    )
}

session = requests.Session()
session.headers.update(HEADERS)


# =========================================================
# ASSET CONFIGURATION
# =========================================================

def load_assets():
    assets = []

    with open(ASSETS_FILE, "r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            normalized = {
                str(k).strip().lower(): str(v).strip()
                for k, v in row.items()
                if k and v is not None
            }

            ticker = (
                normalized.get("ticker")
                or normalized.get("stock_code")
                or normalized.get("code")
            )

            company = (
                normalized.get("company")
                or normalized.get("company_name")
                or normalized.get("name")
            )

            exchange = normalized.get("exchange", "HKEX").upper()

            if not ticker or not company:
                continue

            # ET Net uses the numeric Hong Kong stock code.
            numeric_code = ticker.split(".")[0].strip().lstrip("0")

            if not numeric_code:
                numeric_code = "0"

            assets.append({
                "ticker": ticker,
                "company": company,
                "exchange": exchange,
                "etnet_code": numeric_code,
            })

    return assets


# =========================================================
# HTTP HELPERS
# =========================================================

def get_soup(url):
    try:
        response = session.get(url, timeout=30)
        response.raise_for_status()
        time.sleep(REQUEST_DELAY)

        return BeautifulSoup(response.text, "html.parser")

    except requests.RequestException as error:
        print(f"Request failed: {url}")
        print("Reason:", error)
        return None


# =========================================================
# DATE HELPERS
# =========================================================

def parse_hk_date(text):
    if not text:
        return None

    match = re.search(
        r"(\d{2}/\d{2}/\d{4}\s+\d{1,2}:\d{2})",
        text
    )

    if not match:
        return None

    try:
        local_time = datetime.strptime(
            match.group(1),
            "%d/%m/%Y %H:%M"
        ).replace(tzinfo=HK_TZ)

        return local_time.astimezone(UTC)

    except ValueError:
        return None


# =========================================================
# ARTICLE LINK EXTRACTION
# =========================================================

def extract_news_links(soup):
    articles = {}

    for anchor in soup.find_all("a", href=True):
        href = anchor["href"]

        if "quote_news_detail.php" not in href:
            continue

        full_url = urljoin(BASE_URL, href)
        query = parse_qs(urlparse(full_url).query)

        news_id = query.get("newsid", [None])[0]

        if not news_id:
            continue

        articles[news_id] = {
            "newsid": news_id,
            "url": full_url,
            "link_title": anchor.get_text(" ", strip=True),
        }

    return articles


def extract_blocktrade_links(soup):
    articles = {}

    for anchor in soup.find_all("a", href=True):
        href = anchor["href"]

        if "quote_blocktrade_detail.php" not in href:
            continue

        full_url = urljoin(BASE_URL, href)
        query = parse_qs(urlparse(full_url).query)

        news_id = query.get("newsid", [None])[0]

        if not news_id:
            continue

        articles[news_id] = {
            "newsid": news_id,
            "url": full_url,
            "link_title": anchor.get_text(" ", strip=True),
        }

    return articles


# =========================================================
# LISTING PAGE SCRAPER
# =========================================================

def collect_category_links(asset, category):
    code = asset["etnet_code"]
    collected = {}

    for page in range(1, MAX_PAGES_PER_CATEGORY + 1):

        url = (
            f"{BASE_URL}quote_news_list.php"
            f"?section={category}&code={code}&page={page}"
        )

        print(f"    Listing page {page}: {category}")

        soup = get_soup(url)

        if soup is None:
            break

        page_articles = extract_news_links(soup)

        if not page_articles:
            break

        new_count = 0

        for news_id, article in page_articles.items():
            if news_id not in collected:
                collected[news_id] = article
                new_count += 1

        print(f"      Found: {len(page_articles)} | New: {new_count}")

        if new_count == 0:
            break

    return collected


# =========================================================
# ARTICLE DETAIL SCRAPER
# =========================================================

def scrape_article(article, asset, category):
    soup = get_soup(article["url"])

    if soup is None:
        return None

    title = ""
    published_text = ""
    article_text = ""

    # Article title
    if soup.title:
        title = soup.title.get_text(" ", strip=True)

    # Publication date and article heading
    date_container = soup.select_one(".DivArticleList")

    if date_container:
        container_text = date_container.get_text(" ", strip=True)
        published_text = container_text

        heading = date_container.find(
            ["h1", "h2", "h3", "strong"]
        )

        if heading:
            title = heading.get_text(" ", strip=True)

    # Main article content
    content_container = (
        soup.select_one(".news-detail.DivArticleContent")
        or soup.select_one(".DivArticleContent")
        or soup.select_one("#NewsContent")
        or soup.find("article")
    )

    if content_container:
        article_text = content_container.get_text(
            " ",
            strip=True
        )

    published_at = parse_hk_date(published_text)

    # Fallback: search the page text for a publication date.
    if published_at is None:
        published_at = parse_hk_date(
            soup.get_text(" ", strip=True)
        )

    if not title and not article_text:
        return None

    return {
        "source": "ET Net",
        "source_type": "professional_news_and_commentary",
        "category": category,
        "newsid": article["newsid"],
        "page_ticker": asset["ticker"],
        "page_company": asset["company"],
        "exchange": asset["exchange"],
        "title": title or article.get("link_title", ""),
        "text": article_text,
        "published_at_utc": (
            published_at.isoformat()
            if published_at else None
        ),
        "published_at_hkt": (
            published_at.astimezone(HK_TZ).isoformat()
            if published_at else None
        ),
        "url": article["url"],
        "language_note": (
            "ET Net English page; some articles may be "
            "automatically translated from Chinese."
        ),
    }


# =========================================================
# BLOCK TRADE SCRAPER
# =========================================================

def collect_blocktrade(asset):
    code = asset["etnet_code"]

    main_url = f"{BASE_URL}quote_news.php?code={code}"

    print("  Checking Block Trade News links...")

    soup = get_soup(main_url)

    if soup is None:
        return []

    links = extract_blocktrade_links(soup)

    print(f"  Block trade detail links found: {len(links)}")

    records = []

    for article in links.values():
        record = scrape_article(
            article,
            asset,
            "blocktrade"
        )

        if record:
            records.append(record)

    return records


# =========================================================
# TICKER MATCHING
# =========================================================

def find_explicit_ticker_mentions(record, assets):
    searchable_text = (
        record.get("title", "") + " " +
        record.get("text", "")
    ).lower()

    matches = []

    for asset in assets:
        company = asset["company"].lower()
        ticker = asset["ticker"].split(".")[0]

        company_match = company in searchable_text

        # Avoid treating short numeric codes as reliable
        # matches unless they appear as a standalone code.
        ticker_match = False

        if len(ticker) >= 4:
            ticker_match = bool(
                re.search(
                    rf"(?<!\d){re.escape(ticker)}(?!\d)",
                    searchable_text
                )
            )

        if company_match or ticker_match:
            matches.append(asset["ticker"])

    return matches


# =========================================================
# MAIN COLLECTION
# =========================================================

def main():
    print("\n========== ET NET SCRAPER ==========\n")

    assets = load_assets()

    hk_assets = [
        asset for asset in assets
        if asset["exchange"] == "HKEX"
    ]

    print("Hong Kong assets loaded:", len(hk_assets))

    if not hk_assets:
        print("ERROR: No HKEX assets found in config/assets.csv")
        return

    all_records = []

    for asset in hk_assets:
        print("\n====================================")
        print(
            f"STOCK: {asset['ticker']} - {asset['company']}"
        )
        print("====================================")

        # Five verified news categories
        for category in CATEGORIES:
            print(f"\n  CATEGORY: {category}")

            links = collect_category_links(asset, category)

            print("  Unique article links:", len(links))

            for article in links.values():
                record = scrape_article(
                    article,
                    asset,
                    category
                )

                if record:
                    all_records.append(record)

        # Separate block-trade collection
        blocktrade_records = collect_blocktrade(asset)
        all_records.extend(blocktrade_records)

    # -----------------------------------------------------
    # Deduplicate by news ID + category.
    # Preserve all stock-page associations.
    # -----------------------------------------------------

    unique_records = {}

    for record in all_records:
        key = (
            record.get("newsid"),
            record.get("category")
        )

        if key not in unique_records:
            record["page_tickers"] = [
                record["page_ticker"]
            ]
            unique_records[key] = record

        else:
            existing = unique_records[key]

            if record["page_ticker"] not in existing["page_tickers"]:
                existing["page_tickers"].append(
                    record["page_ticker"]
                )

    all_records = list(unique_records.values())

    # Add explicit ticker matches without assuming that
    # the page ticker is necessarily mentioned in the article.
    for record in all_records:
        record["matched_tickers"] = find_explicit_ticker_mentions(
            record,
            hk_assets
        )

    # -----------------------------------------------------
    # Save raw data
    # -----------------------------------------------------

    raw_file = OUTPUT_DIR / "etnet_all_raw.json"

    with open(raw_file, "w", encoding="utf-8") as file:
        json.dump(
            all_records,
            file,
            ensure_ascii=False,
            indent=2
        )

    # -----------------------------------------------------
    # Filter last 10 days using UTC
    # -----------------------------------------------------

    cutoff = datetime.now(UTC) - timedelta(
        days=LOOKBACK_DAYS
    )

    recent_records = []

    for record in all_records:
        date_text = record.get("published_at_utc")

        if not date_text:
            continue

        try:
            published = datetime.fromisoformat(
                date_text.replace("Z", "+00:00")
            )

            if published >= cutoff:
                recent_records.append(record)

        except ValueError:
            continue

    latest_file = OUTPUT_DIR / "etnet_all_latest.json"

    with open(latest_file, "w", encoding="utf-8") as file:
        json.dump(
            recent_records,
            file,
            ensure_ascii=False,
            indent=2
        )

    # -----------------------------------------------------
    # SUMMARY
    # -----------------------------------------------------

    print("\n\n========== ET NET SUMMARY ==========")

    print("Total raw article records:", len(all_records))
    print("Recent records:", len(recent_records))
    print("Cutoff UTC:", cutoff.isoformat())

    print("\nCATEGORY COUNTS:")

    for category in CATEGORIES + ["blocktrade"]:
        count = sum(
            1 for record in recent_records
            if record["category"] == category
        )

        print(f"{category}: {count}")

    print("\nSTOCK PAGE COVERAGE:")

    for asset in hk_assets:
        count = sum(
            1 for record in recent_records
            if asset["ticker"] in record["page_tickers"]
        )

        print(f"{asset['ticker']}: {count}")

    print("\nEXPLICIT TICKER MENTIONS:")

    for asset in hk_assets:
        count = sum(
            1 for record in recent_records
            if asset["ticker"] in record["matched_tickers"]
        )

        print(f"{asset['ticker']}: {count}")

    print("\nFILES SAVED:")
    print(raw_file)
    print(latest_file)

    print("\n========== SCRAPING COMPLETED ==========")


if __name__ == "__main__":
    main()
