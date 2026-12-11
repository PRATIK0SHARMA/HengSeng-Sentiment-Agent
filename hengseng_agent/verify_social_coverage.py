
import json
from pathlib import Path
from collections import Counter
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
SOCIAL = ROOT / "data" / "raw" / "social"

FILES = {
    "Naver": SOCIAL / "naver_all_latest.json",
    "Daum": SOCIAL / "daum_all_latest.json"
}


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_ticker(record, source):
    if source == "Naver":
        return str(record.get("stockCode", "")).zfill(6)
    return str(record.get("ticker", ""))


def get_date(record, source):
    if source == "Naver":
        return record.get("published_at_utc") or record.get("writtenAt")
    return record.get("published_at")


def get_id(record, source):
    if source == "Naver":
        return record.get("postId") or record.get("id")
    return record.get("article_id")


def main():
    print("========== SOCIAL COVERAGE VERIFICATION ==========")

    for source, path in FILES.items():
        print(f"\n========== {source.upper()} ==========")

        if not path.exists():
            print("FILE NOT FOUND:", path)
            continue

        records = load_json(path)
        print("Total records:", len(records))

        counts = Counter(get_ticker(r, source) for r in records)

        dates = []
        for record in records:
            value = get_date(record, source)
            if value:
                try:
                    dates.append(datetime.fromisoformat(
                        str(value).replace("Z", "+00:00")
                    ))
                except ValueError:
                    pass

        if dates:
            print("Earliest post:", min(dates).isoformat())
            print("Latest post:", max(dates).isoformat())

        print("\nStock-wise counts:")
        for ticker, count in sorted(counts.items()):
            print(f"{ticker}: {count}")

        ids = [
            get_id(r, source)
            for r in records
            if get_id(r, source) is not None
        ]

        print("\nUnique post IDs:", len(set(map(str, ids))))
        print("Duplicate IDs:", len(ids) - len(set(map(str, ids))))

    print("\n========== VERIFICATION COMPLETE ==========")


if __name__ == "__main__":
    main()
