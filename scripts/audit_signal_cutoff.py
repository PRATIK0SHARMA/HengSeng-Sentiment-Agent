
import json
import pandas as pd
from collections import defaultdict
from zoneinfo import ZoneInfo
from datetime import time

SOCIAL_PATH = "data/processed/social_sentiment_results.json"
NEWS_PATH = "data/processed/news_sentiment_results.json"
PRICE_PATH = "data/raw/prices/all_prices.csv"

TIMEZONES = {
    "HKEX": "Asia/Hong_Kong",
    "KRX": "Asia/Seoul"
}

CUTOFFS = {
    "HKEX": time(16, 0),
    "KRX": time(15, 30)
}

with open(SOCIAL_PATH, "r", encoding="utf-8") as file:
    social = json.load(file)

with open(NEWS_PATH, "r", encoding="utf-8") as file:
    news = json.load(file)

prices = pd.read_csv(PRICE_PATH, dtype={"ticker": str})
prices["date"] = pd.to_datetime(
    prices["date"], errors="coerce"
).dt.date

last_price_date = prices["date"].max()

print("Last available price date:", last_price_date)

def audit(records, timestamp_field, dataset_name):
    stats = defaultdict(lambda: {
        "before_or_at_cutoff": 0,
        "after_cutoff": 0,
        "after_last_price_date": 0,
        "invalid": 0
    })

    for record in records:
        exchange = record.get("exchange")
        ticker = str(record.get("ticker") or "")
        timestamp = record.get(timestamp_field)

        if exchange not in TIMEZONES or not ticker or not timestamp:
            continue

        key = (exchange, ticker)

        try:
            dt = pd.Timestamp(timestamp)

            if dt.tzinfo is None:
                dt = dt.tz_localize("UTC")

            local_dt = dt.tz_convert(ZoneInfo(TIMEZONES[exchange]))

            if local_dt.date() > last_price_date:
                stats[key]["after_last_price_date"] += 1

            if local_dt.time().replace(tzinfo=None) <= CUTOFFS[exchange]:
                stats[key]["before_or_at_cutoff"] += 1
            else:
                stats[key]["after_cutoff"] += 1

        except Exception:
            stats[key]["invalid"] += 1

    print("\n" + "=" * 85)
    print(dataset_name)
    print("=" * 85)

    for (exchange, ticker), values in sorted(stats.items()):
        print(
            f"{exchange} | {ticker} | "
            f"Before/at cutoff: {values['before_or_at_cutoff']} | "
            f"After cutoff: {values['after_cutoff']} | "
            f"After last price date: {values['after_last_price_date']} | "
            f"Invalid: {values['invalid']}"
        )

audit(social, "published_at_utc", "SOCIAL SIGNAL CUTOFF AUDIT")
audit(news, "published_date", "NEWS SIGNAL CUTOFF AUDIT")

print("\nCUTOFF AUDIT COMPLETE")

