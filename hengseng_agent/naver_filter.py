
import json
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter

PROJECT_ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = (
    PROJECT_ROOT / "data" / "raw" / "social" / "naver_all_raw.json"
)

OUTPUT_FILE = (
    PROJECT_ROOT / "data" / "raw" / "social" / "naver_all_latest.json"
)

# Same cutoff used in the previous Daum collection,
# so both sources can be compared fairly.
CUTOFF = datetime.fromisoformat(
    "2026-11-27T19:35:53.872670+00:00"
)

STOCKS = {
    "005930": "Samsung Electronics",
    "000660": "SK Hynix",
    "035420": "NAVER",
    "005380": "Hyundai Motor",
    "035720": "Kakao"
}


def parse_date(value):
    if not value:
        return None

    try:
        date = datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        )

        if date.tzinfo is None:
            return None

        return date.astimezone(timezone.utc)

    except (ValueError, TypeError):
        return None


def main():
    print("========== NAVER DATA FILTER ==========")

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        records = json.load(file)

    print("Raw records:", len(records))
    print("Cutoff:", CUTOFF.isoformat())

    filtered = []
    missing_dates = 0
    missing_text = 0
    outside_window = 0

    for record in records:
        ticker = str(record.get("stockCode", "")).zfill(6)

        # Identify the publication date.
        published = parse_date(record.get("writtenAt"))

        if published is None:
            missing_dates += 1
            continue

        # Keep posts containing a title or body.
        title = str(record.get("title") or "").strip()
        body = str(record.get("text") or "").strip()

        if not title and not body:
            missing_text += 1
            continue

        if published < CUTOFF:
            outside_window += 1
            continue

        record["published_at_utc"] = published.isoformat()
        record["source"] = "Naver Finance"
        record["language"] = "ko"

        filtered.append(record)

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        json.dump(filtered, file, ensure_ascii=False, indent=4)

    print("\n========== FILTER SUMMARY ==========")
    print("Raw records:", len(records))
    print("Valid recent records:", len(filtered))
    print("Missing dates:", missing_dates)
    print("Missing title and body:", missing_text)
    print("Outside 10-day window:", outside_window)

    counts = Counter(
        str(record.get("stockCode", "")).zfill(6)
        for record in filtered
    )

    print("\n========== STOCK-WISE SUMMARY ==========")

    for ticker, company in STOCKS.items():
        print(f"{company} ({ticker}): {counts[ticker]}")

    print("\nSaved filtered data to:")
    print(OUTPUT_FILE)

    print("\n========== FILTERING COMPLETE ==========")


if __name__ == "__main__":
    main()
