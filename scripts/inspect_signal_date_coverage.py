
import json
import pandas as pd
from collections import defaultdict
from zoneinfo import ZoneInfo

SOCIAL_PATH = "data/processed/social_sentiment_results.json"
NEWS_PATH = "data/processed/news_sentiment_results.json"
PRICE_PATH = "data/raw/prices/all_prices.csv"

TIMEZONES = {
    "HKEX": "Asia/Hong_Kong",
    "KRX": "Asia/Seoul"
}

with open(SOCIAL_PATH, "r", encoding="utf-8") as file:
    social_records = json.load(file)

with open(NEWS_PATH, "r", encoding="utf-8") as file:
    news_records = json.load(file)

prices = pd.read_csv(
    PRICE_PATH,
    dtype={"ticker": str}
)

prices["date"] = pd.to_datetime(
    prices["date"], errors="coerce"
).dt.date

def inspect_records(records, timestamp_field, dataset_name):
    grouped = defaultdict(list)

    for record in records:
        ticker = str(record.get("ticker") or "")
        exchange = record.get("exchange")

        timestamp = record.get(timestamp_field)

        if not ticker or not exchange or not timestamp:
            continue

        try:
            dt = pd.Timestamp(timestamp)

            if dt.tzinfo is None:
                dt = dt.tz_localize("UTC")

            local_dt = dt.tz_convert(
                ZoneInfo(TIMEZONES[exchange])
            )

            grouped[(exchange, ticker)].append(local_dt)

        except Exception:
            continue

    print("\n" + "=" * 85)
    print(dataset_name)
    print("=" * 85)

    for (exchange, ticker), dates in sorted(grouped.items()):
        unique_dates = sorted(set(d.date() for d in dates))

        print(
            f"{exchange} | {ticker} | "
            f"Records: {len(dates)} | "
            f"Local date range: {unique_dates[0]} to {unique_dates[-1]} | "
            f"Unique local dates: {len(unique_dates)}"
        )

inspect_records(
    social_records,
    "published_at_utc",
    "SOCIAL SENTIMENT DATE COVERAGE"
)

inspect_records(
    news_records,
    "published_date",
    "NEWS SENTIMENT DATE COVERAGE"
)

print("\n" + "=" * 85)
print("PRICE DATE COVERAGE")
print("=" * 85)

for ticker, group in prices.groupby("ticker"):
    dates = sorted(group["date"].dropna().unique())

    print(
        f"{ticker} | Trading days: {len(dates)} | "
        f"Range: {dates[0]} to {dates[-1]}"
    )

print("\nDATE COVERAGE INSPECTION COMPLETE")
