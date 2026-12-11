
import json
from pathlib import Path
from datetime import datetime, timezone
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
SOCIAL = ROOT / "data" / "raw" / "social"

# Same 10-day cutoff used for the other social sources
CUTOFF = datetime.fromisoformat("2026-11-27T19:35:53+00:00")

def main():
    files = sorted(
        SOCIAL.glob("dataset_lihkg*.json"),
        key=lambda p: p.stat().st_mtime,
        reverse=True
    )

    if not files:
        print("LIHKG export not found.")
        return

    with open(files[0], "r", encoding="utf-8") as f:
        records = json.load(f)

    # Group duplicate thread IDs while preserving all matched search terms
    threads = {}

    for r in records:
        thread_id = str(r.get("thread_id", "")).strip()
        created = r.get("created_at")

        if not thread_id or not created:
            continue

        try:
            created_dt = datetime.fromisoformat(
                created.replace("Z", "+00:00")
            )
        except ValueError:
            continue

        if created_dt < CUTOFF:
            continue

        if thread_id not in threads:
            threads[thread_id] = {
                "thread_id": thread_id,
                "title": r.get("title"),
                "created_at": created,
                "thread_url": r.get("thread_url"),
                "source_queries": []
            }

        query = r.get("source_query")
        if query and query not in threads[thread_id]["source_queries"]:
            threads[thread_id]["source_queries"].append(query)

    grouped = defaultdict(list)

    for thread in threads.values():
        for query in thread["source_queries"]:
            grouped[query].append(thread)

    print("========== LIHKG RECENT THREADS ==========")
    print("Raw records:", len(records))
    print("Unique recent threads:", len(threads))

    for query, items in sorted(grouped.items()):
        print(f"\n{query}: {len(items)}")
        for item in items:
            print(
                item["thread_id"],
                "|",
                item["created_at"],
                "|",
                item["title"]
            )

    output = SOCIAL / "lihkg_recent_thread_ids.json"

    with open(output, "w", encoding="utf-8") as f:
        json.dump(
            list(threads.values()),
            f,
            ensure_ascii=False,
            indent=2
        )

    print("\nSaved recent thread list:", output.name)

if __name__ == "__main__":
    main()
