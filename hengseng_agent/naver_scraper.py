
import json
import os
from pathlib import Path

from apify_client import ApifyClient
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

APIFY_TOKEN = os.getenv("APIFY_API_TOKEN")
ACTOR_ID = os.getenv("APIFY_ACTOR_NAVER")

STOCKS = {
    "005930": "Samsung Electronics",
    "000660": "SK Hynix",
    "035420": "NAVER",
    "005380": "Hyundai Motor",
    "035720": "Kakao"
}


def main():
    print("========== NAVER FINANCE SCRAPER ==========")

    if not APIFY_TOKEN:
        print("ERROR: Apify token not found in .env")
        return

    if not ACTOR_ID:
        print("ERROR: Naver Actor ID not found in .env")
        return

    client = ApifyClient(APIFY_TOKEN)

    run_input = {
        "stocks": list(STOCKS.keys()),
        "dateFrom": "2026-11-27",
        "maxResults": 100
    }

    print("Stocks:", ", ".join(STOCKS.values()))
    print("Date from:", run_input["dateFrom"])
    print("Maximum results setting:", run_input["maxResults"])
    print("\nStarting a NEW Apify Actor run...")

    try:
        run = client.actor(ACTOR_ID).call(
            run_input=run_input
        )

        if not run:
            print("ERROR: Actor did not return a run result.")
            return

        print("Actor run completed.")
        print("Run ID:", run.id)

        dataset_id = run.default_dataset_idd

        if not dataset_id:
            print("ERROR: No dataset ID returned.")
            return

        records = list(
            client.dataset(dataset_id).iterate_items()
        )

        output_folder = PROJECT_ROOT / "data" / "raw" / "social"
        output_folder.mkdir(parents=True, exist_ok=True)

        output_file = output_folder / "naver_all_raw.json"

        with open(output_file, "w", encoding="utf-8") as file:
            json.dump(
                records,
                file,
                ensure_ascii=False,
                indent=4
            )

        print("\nTotal records collected:", len(records))
        print("Saved to:", output_file)

        print("\n========== STOCK-WISE SUMMARY ==========")

        for ticker, company in STOCKS.items():
            matching = [
                record for record in records
                if str(record.get("stockCode", "")).zfill(6) == ticker
            ]

            print(f"{company} ({ticker}): {len(matching)} records")

        print("\n========== SCRAPING COMPLETE ==========")

    except Exception as error:
        print("SCRAPING ERROR:", error)


if __name__ == "__main__":
    main()
