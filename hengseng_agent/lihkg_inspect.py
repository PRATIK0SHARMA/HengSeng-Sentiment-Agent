
import json
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
SOCIAL = ROOT / "data" / "raw" / "social"


def main():
    files = sorted(
    SOCIAL.glob("dataset_lihkg*.json"),
    key=lambda p: p.stat().st_mtime,
    reverse=True
    )

    if not files:
        print("ERROR: LIHKG JSON file not found.")
        return

    file_path = files[0]

    print("========== LIHKG DATA INSPECTION ==========")
    print("File:", file_path.name)

    with open(file_path, "r", encoding="utf-8") as file:
        records = json.load(file)

    if isinstance(records, dict):
        print("Top-level structure: Dictionary")
        print("Top-level keys:", list(records.keys()))
        records = records.get("data", records.get("items", []))

    print("Total records:", len(records))

    if not records:
        print("No records found.")
        return

    print("\n========== FIELD NAMES ==========")
    print(list(records[0].keys()))

    print("\n========== SEARCH QUERY COUNTS ==========")
    queries = Counter(
        record.get("source_query", "Unknown")
        for record in records
    )

    for query, count in queries.items():
        print(f"{query}: {count}")

    print("\n========== DATE COVERAGE ==========")
    dates = [
        record.get("created_at")
        for record in records
        if record.get("created_at")
    ]

    print("Records with created_at:", len(dates))
    if dates:
        print("Earliest:", min(dates))
        print("Latest:", max(dates))

    print("\n========== CONTENT CHECK ==========")
    print(
        "Records with title:",
        sum(bool(r.get("title")) for r in records)
    )
    print(
        "Records with content:",
        sum(bool(r.get("content")) for r in records)
    )
    print(
        "Records with thread ID:",
        sum(bool(r.get("thread_id")) for r in records)
    )

    print("\n========== SAMPLE RECORDS ==========")
    for record in records[:3]:
        print("\nThread ID:", record.get("thread_id"))
        print("Title:", record.get("title"))
        print("Search query:", record.get("source_query"))
        print("Created at:", record.get("created_at"))
        print("Content:", str(record.get("content"))[:200])

    print("\n========== INSPECTION COMPLETE ==========")


if __name__ == "__main__":
    main()
