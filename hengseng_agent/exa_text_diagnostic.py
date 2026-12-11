import json
from collections import Counter
from pathlib import Path

path = Path("data/processed/exa_relevance_final.json")

with open(path, encoding="utf-8-sig") as f:
    data = json.load(f)

records = data["records"]

print("=" * 75)
print("EXA FINAL DATASET - TEXT CLEANING DIAGNOSTIC")
print("=" * 75)

print("\nTOTAL RECORDS:", len(records))

print("\nPUBLISHER COUNTS:")
publishers = Counter(r.get("source", "unknown") for r in records)
for name, count in publishers.most_common():
    print(f"{name}: {count}")

print("\nEXCHANGE COUNTS:")
for name, count in Counter(r.get("exchange", "unknown") for r in records).items():
    print(f"{name}: {count}")

print("\nCLASSIFICATION COUNTS:")
for name, count in Counter(r.get("final_classification", "unknown") for r in records).items():
    print(f"{name}: {count}")

print("\nARTICLE TEXT LENGTHS:")
lengths = []
for r in records:
    length = len(r.get("text") or "")
    lengths.append(length)

print("Minimum:", min(lengths))
print("Maximum:", max(lengths))
print("Average:", round(sum(lengths) / len(lengths), 2))
print("Below 500 characters:", sum(x < 500 for x in lengths))
print("Above 4000 characters:", sum(x > 4000 for x in lengths))

print("\nARTICLE RECORDS TO INSPECT:")
for r in records:
    text = r.get("text") or ""
    if len(text) < 500 or len(text) > 4000:
        print(
            f"#{r.get('record_number')} | "
            f"{r.get('ticker')} | "
            f"{r.get('source')} | "
            f"{len(text)} characters | "
            f"{r.get('title')}"
        )

print("\nDUPLICATE RECORDS:")
for r in records:
    if r.get("duplicate_status") == "confirmed_duplicate":
        print(
            f"#{r.get('record_number')} | "
            f"Duplicate of #{r.get('duplicate_of_record')} | "
            f"{r.get('title')}"
        )

print("\nDATE REVIEW FLAGS:")
for r in records:
    if r.get("date_review_status") == "requires_manual_verification":
        print(
            f"#{r.get('record_number')} | "
            f"{r.get('published_date')} | "
            f"{r.get('title')}"
        )

print("\nDIAGNOSTIC COMPLETE")
