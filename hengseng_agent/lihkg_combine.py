
import json
from pathlib import Path
from datetime import datetime, timezone
from collections import defaultdict

ROOT = Path(__file__).resolve().parents[1]
SOCIAL = ROOT / "data" / "raw" / "social"

SEARCH_FILE = (
    SOCIAL / "dataset_lihkg-scraper-en_2026-12-07_20-27-32-632.json"
)

DETAIL_FILES = [
    SOCIAL / "lihkg_thread_detail_test.json",
    SOCIAL / "dataset_lihkg-scraper-en_2026-12-07_20-41-57-941.json",
]

OUTPUT_FILE = SOCIAL / "lihkg_combined_latest.json"

CUTOFF = datetime(2026, 11, 27, 19, 35, 53, tzinfo=timezone.utc)

STOCK_MAPPING = {
    "騰訊": {"ticker": "0700", "company": "Tencent"},
    "阿里巴巴": {"ticker": "9988", "company": "Alibaba"},
    "滙豐": {"ticker": "0005", "company": "HSBC"},
    "友邦": {"ticker": "1299", "company": "AIA Group"},
    "美團": {"ticker": "3690", "company": "Meituan"},
}


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def parse_date(value):
    if not value:
        return None

    try:
        return datetime.fromisoformat(
            value.replace("Z", "+00:00")
        ).astimezone(timezone.utc)
    except (ValueError, TypeError):
        return None


def get_text(record):
    return (
        record.get("content")
        or record.get("own_text")
        or record.get("quoted_text")
        or ""
    ).strip()


def main():
    print("========== LIHKG COMBINATION ==========")

    if not SEARCH_FILE.exists():
        print("ERROR: Original search file not found.")
        return

    for path in DETAIL_FILES:
        if not path.exists():
            print("ERROR: Detail file not found:", path.name)
            return

    search_records = load_json(SEARCH_FILE)

    # Map each original thread to its search keyword.
    metadata = {}

    for record in search_records:
        thread_id = str(record.get("thread_id", "")).strip()
        if not thread_id:
            continue

        if thread_id not in metadata:
            metadata[thread_id] = {
                "thread_id": thread_id,
                "title": record.get("title"),
                "created_at": record.get("created_at"),
                "thread_url": record.get("thread_url"),
                "source_queries": []
            }

        query = record.get("source_query")

        if query and query not in metadata[thread_id]["source_queries"]:
            metadata[thread_id]["source_queries"].append(query)

    # Collect detailed records without confusing replies
    # with separate original threads.
    detailed = defaultdict(list)
    seen = set()
    total_detail_records = 0

    for path in DETAIL_FILES:
        records = load_json(path)
        total_detail_records += len(records)

        for record in records:
            thread_id = str(record.get("thread_id", "")).strip()

            if not thread_id:
                continue

            text = get_text(record)

            # Ignore empty reply records.
            if not text and not record.get("title"):
                continue

            key = (
                thread_id,
                record.get("created_at"),
                record.get("author"),
                text
            )

            if key in seen:
                continue

            seen.add(key)
            detailed[thread_id].append(record)

    final_threads = []

    for thread_id, records in detailed.items():
        original = metadata.get(thread_id)

        if not original:
            print("WARNING: No search metadata for:", thread_id)
            continue

        created = parse_date(original.get("created_at"))

        # Filter using original thread creation date,
        # never the reply date.
        if not created or created < CUTOFF:
            continue

        queries = original["source_queries"]

        stocks = []
        for query in queries:
            if query in STOCK_MAPPING:
                stock = STOCK_MAPPING[query]
                if stock not in stocks:
                    stocks.append(stock)

        main_posts = [
            r for r in records if r.get("title")
        ]

        replies = [
            {
                "author": r.get("author"),
                "created_at": r.get("created_at"),
                "text": get_text(r),
                "like_count": r.get("like_count"),
                "dislike_count": r.get("dislike_count")
            }
            for r in records
            if not r.get("title") and get_text(r)
        ]

        main_content = ""
        if main_posts:
            main_content = get_text(main_posts[0])

        final_threads.append({
            "thread_id": thread_id,
            "title": original.get("title"),
            "created_at": original.get("created_at"),
            "thread_url": original.get("thread_url"),
            "source_queries": queries,
            "stocks": stocks,
            "main_content": main_content,
            "replies": replies,
            "reply_count_collected": len(replies),
            "source": "LIHKG"
        })

    final_threads.sort(
        key=lambda x: x["created_at"],
        reverse=True
    )

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(
            final_threads,
            f,
            ensure_ascii=False,
            indent=2
        )

    print("Search records:", len(search_records))
    print("Detailed records:", total_detail_records)
    print("Unique detailed threads:", len(detailed))
    print("Final recent threads:", len(final_threads))
    print("Output:", OUTPUT_FILE.name)

    print("\n========== STOCK COVERAGE ==========")

    counts = defaultdict(int)

    for thread in final_threads:
        for stock in thread["stocks"]:
            counts[stock["ticker"]] += 1

    for ticker, company in [
        ("0700", "Tencent"),
        ("9988", "Alibaba"),
        ("0005", "HSBC"),
        ("1299", "AIA Group"),
        ("3690", "Meituan")
    ]:
        print(f"{ticker} {company}: {counts[ticker]} threads")

    print("\n========== CONTENT VERIFICATION ==========")
    print(
        "Threads with main text:",
        sum(bool(t["main_content"]) for t in final_threads)
    )
    print(
        "Total collected replies:",
        sum(t["reply_count_collected"] for t in final_threads)
    )

    print("\nSUCCESS: LIHKG combination completed.")


if __name__ == "__main__":
    main()
