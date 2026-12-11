
import json
from collections import Counter, defaultdict

path = "data/processed/news_sentiment_results.json"

with open(path, "r", encoding="utf-8") as file:
    records = json.load(file)

print("=" * 75)
print("NEWS SENTIMENT INSPECTION")
print("=" * 75)

print("Total records:", len(records))

print("\nSENTIMENT BY TICKER")
groups = defaultdict(Counter)

for record in records:
    groups[str(record.get("ticker"))][
        record.get("sentiment_label", "unknown")
    ] += 1

for ticker, counts in sorted(groups.items()):
    print(
        f"{ticker}: "
        f"Positive={counts['positive']}, "
        f"Neutral={counts['neutral']}, "
        f"Negative={counts['negative']}"
    )

print("\n" + "=" * 75)
print("ALL POSITIVE AND NEGATIVE ARTICLES")
print("=" * 75)

for record in records:
    if record.get("sentiment_label") in ["positive", "negative"]:
        print("\nTicker:", record.get("ticker"))
        print("Company:", record.get("company"))
        print("Title:", record.get("title"))
        print("Sentiment:", record.get("sentiment_label"))
        print("Confidence:", record.get("sentiment_confidence"))
        print("Text preview:", (record.get("text") or "")[:500])

print("\n" + "=" * 75)
print("SAMPLE NEUTRAL ARTICLES")
print("=" * 75)

neutral = [
    record for record in records
    if record.get("sentiment_label") == "neutral"
]

for record in neutral[:10]:
    print("\nTicker:", record.get("ticker"))
    print("Title:", record.get("title"))
    print("Confidence:", record.get("sentiment_confidence"))
    print("Text preview:", (record.get("text") or "")[:350])

print("\nINSPECTION COMPLETE")
