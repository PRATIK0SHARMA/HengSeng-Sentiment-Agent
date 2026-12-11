
import json
import os
from pathlib import Path

from apify_client import ApifyClient
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

APIFY_TOKEN = os.getenv("APIFY_API_TOKEN")

RUN_ID = "qvmTPgh56X8aMHoX9"

STOCKS = {
    "005930": "Samsung Electronics",
    "000660": "SK Hynix",
    "035420": "NAVER",
    "005380": "Hyundai Motor",
    "035720": "Kakao"
}


def main():
    if not APIFY_TOKEN:
        print("ERROR: Apify token not found.")
        return

    client = ApifyClient(APIFY_TOKEN)

    print("Retrieving successful Apify run:", RUN_ID)

    run = client.run(RUN_ID).get()

    print("Run status:", run.status)

    dataset_id = run.default_dataset_id

    if not dataset_id:
        print("ERROR: Dataset ID not found.")
        return

    records = list(
        client.dataset(dataset_id).iterate_items()
    )

    output_folder = PROJECT_ROOT / "data" / "raw" / "social"
    output_folder.mkdir(parents=True, exist_ok=True)

    output_file = output_folder / "naver_all_raw.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(records, file, ensure_ascii=False, indent=4)

    print("\nTotal records recovered:", len(records))
    print("Saved to:", output_file)

    print("\n========== STOCK-WISE SUMMARY ==========")

    for ticker, company in STOCKS.items():
        matching = [
            record for record in records
            if str(record.get("stockCode", "")).zfill(6) == ticker
        ]

        print(f"{company} ({ticker}): {len(matching)} records")

    print("\nRECOVERY COMPLETE")


if __name__ == "__main__":
    main()
