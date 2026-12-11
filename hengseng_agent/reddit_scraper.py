
import os
import json
from pathlib import Path
from datetime import datetime, timezone, timedelta

from dotenv import load_dotenv
from apify_client import ApifyClient

load_dotenv()

APIFY_TOKEN = os.getenv("APIFY_API_TOKEN")
ACTOR_ID = os.getenv(
    "APIFY_ACTOR_REDDIT",
    "themineworks/reddit-scraper"
)

if not APIFY_TOKEN:
    raise ValueError("APIFY_API_TOKEN is missing from .env")

client = ApifyClient(APIFY_TOKEN)


def collect_reddit_posts(
    stock_name="Samsung Electronics",
    ticker="005930",
    max_posts=20
):
    print("\n========== REDDIT SCRAPER ==========")
    print("Stock:", stock_name)
    print("Ticker:", ticker)
    print("Maximum posts:", max_posts)

    # Actor input
    run_input = {
        "dataSource": "live",
        "maxPosts": max_posts,
        "mode": "search",
        "searchQuery": f'"{stock_name}" OR "{ticker}" OR "삼성전자"',
        "subreddits": [],
        "username": "",
        "sortBy": "new",
        "includeComments": True,
        "maxCommentsPerPost": 5,
        "maxDepth": 2,
        "skipPinnedPosts": True,
        "monitorMode": False
    }

    # Start Actor
    print("\nStarting Reddit Actor...")

    run = client.actor(ACTOR_ID).call(
        run_input=run_input
    )

    if not run:
        raise RuntimeError(
            "Reddit Actor did not complete successfully."
        )

    # Get run and dataset IDs
    if isinstance(run, dict):
        run_id = run.get("id")
        dataset_id = (
            run.get("defaultDatasetId")
            or run.get("default_dataset_id")
        )
    else:
        run_id = run.id
        dataset_id = run.default_dataset_id

    if not dataset_id:
        raise RuntimeError(
            "No dataset ID returned by Reddit Actor."
        )

    print("Actor run completed.")
    print("Run ID:", run_id)

    # Retrieve records
    dataset = client.dataset(dataset_id)
    raw_records = dataset.list_items().items

    # Calculate exact 10-day cutoff in UTC
    cutoff = datetime.now(timezone.utc) - timedelta(days=10)

    filtered_records = []
    missing_dates = 0

    for post in raw_records:

        if not isinstance(post, dict):
            continue

        created_utc = post.get("created_utc")

        if created_utc is None:
            missing_dates += 1
            continue

        try:
            post_date = datetime.fromtimestamp(
                float(created_utc),
                tz=timezone.utc
            )

            if cutoff <= post_date <= datetime.now(timezone.utc):
                filtered_records.append(post)

        except (ValueError, TypeError, OSError):
            missing_dates += 1

    # Display date filtering summary
    print("\n========== DATE FILTER SUMMARY ==========")
    print("Raw records:", len(raw_records))
    print("Posts from last 10 days:", len(filtered_records))
    print(
        "Posts excluded:",
        len(raw_records) - len(filtered_records)
    )
    print("Posts with missing/invalid dates:", missing_dates)
    print("Cutoff (UTC):", cutoff.isoformat())

    # Create output directory
    output_dir = Path("data/raw/social")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Save original raw data
    raw_file = output_dir / f"reddit_{ticker}_raw.json"

    with open(raw_file, "w", encoding="utf-8") as file:
        json.dump(
            raw_records,
            file,
            ensure_ascii=False,
            indent=2
        )

    # Save filtered data
    output_file = output_dir / f"reddit_{ticker}_latest.json"

    with open(output_file, "w", encoding="utf-8") as file:
        json.dump(
            filtered_records,
            file,
            ensure_ascii=False,
            indent=2
        )

    print("\n========== SAVING SUMMARY ==========")
    print("Raw data saved to:", raw_file.resolve())
    print("Filtered data saved to:", output_file.resolve())

    print("\n========== SCRAPING COMPLETE ==========")

    return filtered_records


# Run the scraper when this file is executed as a module
if __name__ == "__main__":
    collect_reddit_posts()
