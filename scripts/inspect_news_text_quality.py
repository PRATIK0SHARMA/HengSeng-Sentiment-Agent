import json
from collections import Counter

path = "data/processed/exa_sentiment_candidates_clean.json"

with open(path, "r", encoding="utf-8") as file:
    data = json.load(file)

records = data["records"]

lengths = []
missing_text = []
short_text = []
long_text = []

for record in records:
    title = str(record.get("title") or "").strip()
    text = str(record.get("text") or "").strip()

    combined_text = f"{title}. {text}".strip()
    length = len(combined_text)

    lengths.append(length)

    if not text:
        missing_text.append(record)
    elif length < 100:
        short_text.append(record)

    if length > 5000:
        long_text.append(record)

print("=" * 75)
print("EXA NEWS TEXT QUALITY REPORT")
print("=" * 75)

print("Total articles:", len(records))
print("Missing article text:", len(missing_text))
print("Short articles (under 100 characters):", len(short_text))
print("Very long articles (over 5,000 characters):", len(long_text))

if lengths:
    print("\nText length statistics:")
    print("Minimum:", min(lengths))
    print("Maximum:", max(lengths))
    print("Average:", round(sum(lengths) / len(lengths), 2))

print("\n" + "=" * 75)
print("SAMPLE ARTICLES")
print("=" * 75)

for index, record in enumerate(records[:5], start=1):
    title = record.get("title") or ""
    text = record.get("text") or ""

    print(f"\nARTICLE {index}")
    print("Ticker:", record.get("ticker"))
    print("Company:", record.get("company"))
    print("Title:", title[:200])
    print("Text length:", len(text))
    print("Text preview:", text[:400].replace("\n", " "))

print("\n" + "=" * 75)
print("TEXT QUALITY CHECK COMPLETE")
print("=" * 75)