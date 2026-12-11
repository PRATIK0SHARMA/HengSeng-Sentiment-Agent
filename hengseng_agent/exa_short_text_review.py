import json
from pathlib import Path

path = Path("data/processed/exa_relevance_final.json")

with open(path, encoding="utf-8-sig") as f:
    data = json.load(f)

records = data["records"]
short_records = [
    r for r in records
    if len(r.get("text") or "") < 500
]

print("=" * 75)
print("FULL TEXT REVIEW - SHORT EXA ARTICLES")
print("=" * 75)
print("Short articles found:", len(short_records))

for r in short_records:
    print("\n" + "=" * 75)
    print(
        f"RECORD #{r.get('record_number')} | "
        f"TICKER: {r.get('ticker')} | "
        f"COMPANY: {r.get('company')}"
    )
    print("TITLE:", r.get("title"))
    print("PUBLISHER:", r.get("source"))
    print("PUBLISHED:", r.get("published_date"))
    print("CLASSIFICATION:", r.get("final_classification"))
    print("TEXT LENGTH:", len(r.get("text") or ""))
    print("\nFULL EXTRACTED TEXT:\n")
    print(r.get("text") or "[NO TEXT]")

print("\n" + "=" * 75)
print("SHORT ARTICLE REVIEW COMPLETE")
