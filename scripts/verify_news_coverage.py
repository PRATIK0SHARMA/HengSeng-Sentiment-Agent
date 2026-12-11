
import json
from collections import defaultdict
from datetime import datetime

path = "data/processed/exa_sentiment_candidates_clean.json"

with open(path, "r", encoding="utf-8") as file:
    data = json.load(file)

records = data["records"]

ticker_groups = defaultdict(list)

for record in records:
    ticker = str(record.get("ticker") or "UNKNOWN")
    ticker_groups[ticker].append(record)

print("=" * 75)
print("EXA NEWS COVERAGE BY TICKER")
print("=" * 75)

for ticker, items in sorted(ticker_groups.items()):
    dates = []

    for item in items:
        published = item.get("published_date")

        if published:
            try:
                date = datetime.fromisoformat(
                    published.replace("Z", "+00:00")
                )
                dates.append(date)
            except ValueError:
                pass

    company = items[0].get("company")

    print(f"\nTicker: {ticker} | Company: {company}")
    print("Articles:", len(items))

    if dates:
        print("Earliest:", min(dates).isoformat())
        print("Latest:  ", max(dates).isoformat())
    else:
        print("No valid publication dates")

print("\n" + "=" * 75)
print("TOTAL NEWS RECORDS:", len(records))
print("TICKERS COVERED:", len(ticker_groups))
print("=" * 75)
