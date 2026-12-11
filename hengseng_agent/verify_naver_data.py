
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

file_path = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "social"
    / "naver_005930_api_test.json"
)


def main():

    print("========== NAVER DATA VERIFICATION ==========")

    with open(file_path, "r", encoding="utf-8") as file:
        records = json.load(file)

    print("File exists: Yes")
    print("Total records:", len(records))

    if records:
        print("\nAvailable fields:")
        print(list(records[0].keys()))

        print("\nFirst post title:")
        print(records[0].get("title"))

        print("\nFirst post text:")
        print(records[0].get("text"))

        print("\nStock code:")
        print(records[0].get("stockCode"))

        print("\nPublication date:")
        print(records[0].get("writtenAt"))

    print("\n========== VERIFICATION COMPLETE ==========")


if __name__ == "__main__":
    main()
