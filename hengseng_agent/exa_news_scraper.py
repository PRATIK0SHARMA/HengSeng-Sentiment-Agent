
import os
import json
import time

from pathlib import Path
from datetime import datetime, timedelta, timezone

import pandas as pd
from dotenv import load_dotenv
from exa_py import Exa


# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

ASSETS_FILE = BASE_DIR / "config" / "assets.csv"
OUTPUT_DIR = BASE_DIR / "data" / "raw" / "news"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

RAW_FILE = OUTPUT_DIR / "exa_all_raw.json"
LATEST_FILE = OUTPUT_DIR / "exa_all_latest.json"

DAYS_BACK = 10
RESULTS_PER_ASSET = 10
MAX_ARTICLE_CHARACTERS = 5000

load_dotenv(BASE_DIR / ".env")


# ==========================================
# INITIALIZE EXA
# ==========================================

api_key = os.getenv("EXA_API_KEY")

if not api_key:
    raise ValueError(
        "EXA_API_KEY not found. Check your project's .env file."
    )

exa = Exa(api_key=api_key)


# ==========================================
# LOAD ASSETS
# ==========================================

def load_assets():

    df = pd.read_csv(
        ASSETS_FILE,
        dtype=str,
        encoding="utf-8-sig"
    ).fillna("")

    df.columns = [
        str(col).strip().lower()
        for col in df.columns
    ]

    required = [
        "exchange",
        "ticker",
        "company",
        "yfinance_symbol",
        "search_terms"
    ]

    missing = [
        col for col in required
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing columns in assets.csv: {missing}"
        )

    assets = []

    for _, row in df.iterrows():

        terms = [
            term.strip()
            for term in row["search_terms"].split(";")
            if term.strip()
        ]

        assets.append({
            "exchange": row["exchange"].strip(),
            "ticker": row["ticker"].strip(),
            "company": row["company"].strip(),
            "yfinance_symbol": row["yfinance_symbol"].strip(),
            "search_terms": terms
        })

    return assets


# ==========================================
# DATE HELPERS
# ==========================================

def get_date_window():

    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(days=DAYS_BACK)

    return (
        cutoff.strftime("%Y-%m-%d"),
        now.strftime("%Y-%m-%d")
    )


def normalize_published_date(value):

    if not value:
        return None

    try:
        parsed = pd.to_datetime(
            value,
            utc=True,
            errors="coerce"
        )

        if pd.isna(parsed):
            return None

        return parsed.isoformat()

    except Exception:
        return None


# ==========================================
# BUILD SEARCH QUERY
# ==========================================

def build_query(asset):

    company = asset["company"]
    ticker = asset["ticker"]
    symbol = asset["yfinance_symbol"]

    # Use company name and exchange identifiers to
    # reduce irrelevant results.
    return (
        f'"{company}" "{ticker}" '
        f'"{symbol}" stock market news'
    )


# ==========================================
# SEARCH ONE ASSET
# ==========================================

def search_asset(asset, start_date, end_date):

    query = build_query(asset)

    print("\n" + "=" * 60)
    print(f"Company : {asset['company']}")
    print(f"Exchange: {asset['exchange']}")
    print(f"Ticker  : {asset['ticker']}")
    print(f"Query   : {query}")
    print("=" * 60)

    try:

        response = exa.search(
            query,
            type="auto",
            category="news",
            num_results=RESULTS_PER_ASSET,
            start_published_date=start_date,
            end_published_date=end_date,
            contents={
                "text": {
                    "max_characters": MAX_ARTICLE_CHARACTERS
                }
            }
        )

        results = []

        for item in response.results:

            published = normalize_published_date(
                getattr(item, "published_date", None)
            )

            record = {
                "source": "exa",
                "exchange": asset["exchange"],
                "ticker": asset["ticker"],
                "company": asset["company"],
                "yfinance_symbol": asset["yfinance_symbol"],
                "title": getattr(item, "title", None),
                "url": getattr(item, "url", None),
                "published_date": published,
                "author": getattr(item, "author", None),
                "text": getattr(item, "text", None),
                "search_query": query,
                "collected_at": datetime.now(
                    timezone.utc
                ).isoformat()
            }

            results.append(record)

        print(f"Results returned: {len(results)}")

        with_text = sum(
            1 for item in results
            if item["text"] and item["text"].strip()
        )

        print(f"Results with article text: {with_text}")

        return results

    except Exception as error:

        print(
            f"ERROR searching {asset['ticker']}: {error}"
        )

        return []


# ==========================================
# FILTER AND DEDUPLICATE
# ==========================================

def filter_recent_records(records, start_date, end_date):

    start = pd.Timestamp(start_date, tz="UTC")
    end = pd.Timestamp(end_date, tz="UTC")

    filtered = []

    for record in records:

        published = record.get("published_date")

        if not published:
            continue

        date = pd.to_datetime(
            published,
            utc=True,
            errors="coerce"
        )

        if pd.isna(date):
            continue

        if start <= date <= end:
            filtered.append(record)

    # Remove duplicate URLs within each ticker.
    unique = []
    seen = set()

    for record in filtered:

        url = record.get("url")

        if not url:
            continue

        key = (
            record["ticker"],
            url.rstrip("/").lower()
        )

        if key in seen:
            continue

        seen.add(key)
        unique.append(record)

    return unique


# ==========================================
# SAVE JSON
# ==========================================

def save_json(file_path, records):

    with open(
        file_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            records,
            file,
            ensure_ascii=False,
            indent=2
        )


# ==========================================
# MAIN
# ==========================================

def main():

    print("\nHENGSENG EXA NEWS COLLECTION")
    print("=" * 60)

    start_date, end_date = get_date_window()

    print(f"Publication window: {start_date} to {end_date}")
    print(f"Results per asset: {RESULTS_PER_ASSET}")

    assets = load_assets()

    print(f"Assets loaded: {len(assets)}")

    all_records = []

    successful_searches = 0
    failed_searches = 0

    for index, asset in enumerate(assets, start=1):

        print(
            f"\nProcessing asset {index}/{len(assets)}"
        )

        records = search_asset(
            asset,
            start_date,
            end_date
        )

        if records:
            successful_searches += 1
        else:
            failed_searches += 1

        all_records.extend(records)

        # Avoid sending requests too rapidly.
        if index < len(assets):
            time.sleep(1)

    # Save unfiltered results for audit purposes.
    save_json(RAW_FILE, all_records)

    recent_records = filter_recent_records(
        all_records,
        start_date,
        end_date
    )

    save_json(LATEST_FILE, recent_records)

    print("\n" + "=" * 60)
    print("EXA COLLECTION SUMMARY")
    print("=" * 60)

    print(f"Successful searches: {successful_searches}")
    print(f"Empty/failed searches: {failed_searches}")
    print(f"Raw results: {len(all_records)}")
    print(f"Recent unique articles: {len(recent_records)}")

    with_text = sum(
        1 for item in recent_records
        if item.get("text") and item["text"].strip()
    )

    without_text = len(recent_records) - with_text

    print(f"Recent articles with text: {with_text}")
    print(f"Recent articles without text: {without_text}")

    print("\nARTICLES PER STOCK")

    if recent_records:

        summary = (
            pd.DataFrame(recent_records)
            .groupby(
                ["exchange", "ticker", "company"]
            )
            .size()
            .reset_index(name="articles")
        )

        print(summary.to_string(index=False))

    else:

        print("No recent articles found.")

    print("\nOUTPUT FILES")
    print(f"Raw: {RAW_FILE}")
    print(f"Recent: {LATEST_FILE}")

    print("\nEXA NEWS COLLECTION FINISHED.")


if __name__ == "__main__":
    main()
