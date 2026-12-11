
import json
from pathlib import Path

BASE = Path("data/raw/social")

FILES = {
    "NAVER": "naver_all_latest.json",
    "DAUM": "daum_all_latest.json",
    "LIHKG": "lihkg_combined_latest.json",
    "TELEGRAM": "telegram_hongkongstocks_test.json",
}

for source, filename in FILES.items():
    path = BASE / filename

    print("\n" + "=" * 70)
    print(f"SOURCE: {source}")
    print("=" * 70)

    with open(path, "r", encoding="utf-8") as f:
        records = json.load(f)

    print("Total records:", len(records))

    if source == "TELEGRAM":
        posts = [
            r for r in records
            if r.get("type") not in ("profile", "channel", "group")
        ]

        print("Possible post records:", len(posts))

        for i, record in enumerate(posts[:2], start=1):
            print(f"\nPOST {i}")
            for key, value in record.items():
                print(f"{key}: {str(value)[:250]}")

    elif source == "LIHKG":
        for i, record in enumerate(records[:2], start=1):
            print(f"\nTHREAD {i}")
            for key, value in record.items():
                print(f"{key}: {str(value)[:400]}")

    else:
        for i, record in enumerate(records[:2], start=1):
            print(f"\nRECORD {i}")
            for key, value in record.items():
                print(f"{key}: {str(value)[:250]}")

print("\nINSPECTION COMPLETED")
