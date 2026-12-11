
import json
from collections import defaultdict, Counter
from pathlib import Path

path = Path("data/raw/social/daum_all_raw.json")

with path.open("r", encoding="utf-8") as f:
    records = json.load(f)

print("TOTAL RAW RECORDS:", len(records))

if records:
    print("\nAVAILABLE FIELDS:")
    print(list(records[0].keys()))

groups = defaultdict(list)

for record in records:
    ticker = str(record.get("ticker", "UNKNOWN"))
    groups[ticker].append(record)

print("\nRECORDS BY TICKER:")

for ticker, posts in groups.items():
    print(f"\n{'=' * 45}")
    print(ticker, "- Records:", len(posts))

    for post in posts[:3]:
        print("\nPost ID:", post.get("post_id"))
        print("Title:", post.get("title"))
        print("Date:", post.get("published_at"))
        print("Body:", str(post.get("body", ""))[:250])
        print("URL:", post.get("url"))

print("\nDUPLICATE POST IDs ACROSS TICKERS:")

id_tickers = defaultdict(set)

for record in records:
    post_id = str(record.get("post_id"))
    id_tickers[post_id].add(str(record.get("ticker")))

for post_id, tickers in id_tickers.items():
    if len(tickers) > 1:
        print(post_id, "appears under:", sorted(tickers))
