
import json
from pathlib import Path
from urllib.parse import urlparse
from collections import Counter, defaultdict

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
NEWS_FILE = BASE_DIR / "data" / "raw" / "news" / "exa_all_latest.json"


def main():

    print("=" * 70)
    print("EXA NEWS DATA QUALITY VERIFICATION")
    print("=" * 70)

    with open(NEWS_FILE, "r", encoding="utf-8") as file:
        records = json.load(file)

    df = pd.DataFrame(records)

    print(f"\nTotal records: {len(df)}")

    # 1. Required fields
    print("\n1. REQUIRED FIELD CHECK")
    print("-" * 70)

    required = [
        "ticker", "company", "title",
        "url", "published_date", "text"
    ]

    for column in required:
        missing = df[column].isna().sum()
        print(f"{column}: {missing} missing")

    # 2. Date coverage
    print("\n2. PUBLICATION DATE COVERAGE")
    print("-" * 70)

    df["published_date"] = pd.to_datetime(
        df["published_date"],
        utc=True,
        errors="coerce"
    )

    print("Earliest:", df["published_date"].min())
    print("Latest  :", df["published_date"].max())
    print("Invalid dates:", df["published_date"].isna().sum())

    # 3. Article counts per ticker
    print("\n3. ARTICLES PER TICKER")
    print("-" * 70)

    print(
        df.groupby(["exchange", "ticker", "company"])
          .size()
          .to_string()
    )

    # 4. Global URL duplication
    print("\n4. DUPLICATE URL CHECK")
    print("-" * 70)

    df["normalized_url"] = (
        df["url"]
        .fillna("")
        .str.strip()
        .str.rstrip("/")
        .str.lower()
    )

    print(
        "Duplicate URLs across all tickers:",
        df["normalized_url"].duplicated().sum()
    )

    url_tickers = defaultdict(set)

    for _, row in df.iterrows():
        if row["normalized_url"]:
            url_tickers[row["normalized_url"]].add(
                row["ticker"]
            )

    cross_ticker = {
        url: tickers
        for url, tickers in url_tickers.items()
        if len(tickers) > 1
    }

    print("URLs assigned to multiple tickers:", len(cross_ticker))

    for url, tickers in list(cross_ticker.items())[:10]:
        print(f"{sorted(tickers)} -> {url}")

    # 5. Publisher/domain distribution
    print("\n5. PUBLISHER DISTRIBUTION")
    print("-" * 70)

    df["domain"] = df["url"].apply(
        lambda value: (
            urlparse(value).netloc.lower().replace("www.", "")
            if isinstance(value, str) and value
            else "unknown"
        )
    )

    print(df["domain"].value_counts().head(20).to_string())

    # 6. Sample article inspection
    print("\n6. SAMPLE ARTICLES — TWO PER STOCK")
    print("-" * 70)

    for ticker, group in df.groupby("ticker", sort=True):

        print(f"\nSTOCK: {ticker} — {group.iloc[0]['company']}")

        for _, row in group.head(2).iterrows():

            print("\nTitle:", row.get("title"))
            print("Date:", row["published_date"])
            print("Domain:", row["domain"])
            print("URL:", row.get("url"))

            text = row.get("text")

            if isinstance(text, str):
                print("Text preview:", text[:450].replace("\n", " "))
            else:
                print("Text preview: unavailable")

            print("-" * 50)

    # 7. Text length
    print("\n7. ARTICLE TEXT LENGTH")
    print("-" * 70)

    df["text_length"] = (
        df["text"]
        .fillna("")
        .astype(str)
        .str.len()
    )

    print("Average characters:", round(df["text_length"].mean(), 2))
    print("Minimum characters:", df["text_length"].min())
    print("Maximum characters:", df["text_length"].max())
    print("Articles under 200 characters:", (df["text_length"] < 200).sum())

    print("\nEXA VERIFICATION FINISHED.")


if __name__ == "__main__":
    main()
