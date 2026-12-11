import json
from pathlib import Path

path = Path("data/processed/exa_sentiment_candidates_clean.json")

with open(path, encoding="utf-8-sig") as f:
    data = json.load(f)

target_numbers = {11, 15, 16, 32, 33, 43}

records = [
    r for r in data["records"]
    if r.get("record_number") in target_numbers
]

print("=" * 85)
print("LONG ARTICLE BODY REVIEW - HKEX BATCH 1")
print("=" * 85)
print("Records found:", len(records))

for r in records:
    text = r.get("cleaned_text") or ""

    print("\n" + "=" * 85)
    print(
        f"RECORD #{r.get('record_number')} | "
        f"TICKER: {r.get('ticker')} | "
        f"COMPANY: {r.get('company')}"
    )
    print("TITLE:", r.get("title"))
    print("PUBLISHED:", r.get("published_date"))
    print("CLASSIFICATION:", r.get("final_classification"))
    print("ORIGINAL LENGTH:", r.get("original_text_length"))
    print("CLEANED LENGTH:", len(text))
    print("FLAGS:", r.get("text_quality_flags"))

    print("\n--- BEGINNING OF ARTICLE (first 1800 characters) ---")
    print(text[:1800])

    print("\n--- END OF ARTICLE (last 1200 characters) ---")
    print(text[-1200:])

print("\n" + "=" * 85)
print("HKEX BATCH 1 REVIEW COMPLETE")
