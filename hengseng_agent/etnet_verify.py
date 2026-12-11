
import json
from collections import Counter, defaultdict
from pathlib import Path

FILE = Path("data/raw/news/etnet_all_latest.json")

with open(FILE, "r", encoding="utf-8") as f:
    records = json.load(f)

print("\n========== ET NET DATA QUALITY AUDIT ==========")

print("\nTOTAL RECORDS:", len(records))

# Category-level quality
category_stats = defaultdict(Counter)

for record in records:
    category = record.get("category", "unknown")
    category_stats[category]["total"] += 1

    if record.get("text", "").strip():
        category_stats[category]["with_text"] += 1
    else:
        category_stats[category]["without_text"] += 1

    if record.get("published_at_utc"):
        category_stats[category]["with_date"] += 1

print("\n========== CATEGORY QUALITY ==========")

for category, stats in sorted(category_stats.items()):
    print(f"\n{category}")
    print("  Total:", stats["total"])
    print("  With text:", stats["with_text"])
    print("  Without text:", stats["without_text"])
    print("  With date:", stats["with_date"])

# Stock-page associations
print("\n========== PAGE TICKER COVERAGE ==========")

ticker_counts = Counter()

for record in records:
    for ticker in record.get("page_tickers", []):
        ticker_counts[ticker] += 1

for ticker, count in sorted(ticker_counts.items()):
    print(f"{ticker}: {count}")

# Explicit mentions
print("\n========== EXPLICIT TICKER MATCHES ==========")

mention_counts = Counter()

for record in records:
    for ticker in record.get("matched_tickers", []):
        mention_counts[ticker] += 1

for ticker, count in sorted(mention_counts.items()):
    print(f"{ticker}: {count}")

# Inspect related articles without explicit ticker matches
print("\n========== RELATED ARTICLES WITHOUT TICKER MATCH ==========")

unmatched = [
    r for r in records
    if r.get("category") == "related"
    and not r.get("matched_tickers")
]

print("Unmatched related articles:", len(unmatched))

for record in unmatched[:8]:
    print("\nTitle:", record.get("title"))
    print("Page ticker:", record.get("page_ticker"))
    print("Text preview:", record.get("text", "")[:250])

# Inspect block trade records
print("\n========== BLOCK TRADE SAMPLE ==========")

blocktrade = [
    r for r in records
    if r.get("category") == "blocktrade"
]

print("Block trade records:", len(blocktrade))

for record in blocktrade[:5]:
    print("\nTitle:", record.get("title"))
    print("Page ticker:", record.get("page_ticker"))
    print("Has text:", bool(record.get("text")))
    print("Text preview:", record.get("text", "")[:250])

# Missing article text
missing_text = [
    r for r in records
    if not r.get("text", "").strip()
]

print("\n========== RECORDS WITHOUT ARTICLE TEXT ==========")
print("Count:", len(missing_text))

for record in missing_text[:10]:
    print(
        record.get("category"),
        record.get("page_ticker"),
        record.get("newsid"),
        record.get("title")
    )

print("\n========== AUDIT COMPLETED ==========")
