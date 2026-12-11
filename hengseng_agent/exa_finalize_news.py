
import json
from pathlib import Path
from collections import defaultdict

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"

CANDIDATES_FILE = PROCESSED_DIR / "exa_sentiment_candidates.json"
REVIEW_FILE = PROCESSED_DIR / "exa_manual_review.json"

OUTPUT_CANDIDATES = PROCESSED_DIR / "exa_final_sentiment_candidates.json"
OUTPUT_MARKET = PROCESSED_DIR / "exa_market_news.json"
OUTPUT_EXCLUDED = PROCESSED_DIR / "exa_excluded_records.json"
OUTPUT_REPORT = PROCESSED_DIR / "exa_finalization_report.json"


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def normalize_url(record):
    return (record.get("url") or "").strip().rstrip("/").lower()


def main():
    print("=" * 70)
    print("EXA NEWS FINALIZATION")
    print("=" * 70)

    candidates = load_json(CANDIDATES_FILE)
    review = load_json(REVIEW_FILE)

    if not isinstance(candidates, list) or not isinstance(review, list):
        raise ValueError("Expected both input JSON files to contain lists.")

    final_candidates = list(candidates)
    market_news = []
    excluded = []

    # Identify quote/profile pages and duplicate market-wide articles.
    duplicate_groups = defaultdict(list)

    for record in review:
        issues = record.get("quality_issues", [])
        url = normalize_url(record)
        title = (record.get("title") or "").lower()

        is_quote_page = (
            "possible_stock_quote_or_profile_page" in issues
            or "/quote/" in url
            or "stock price, news, quote" in title
        )

        if is_quote_page:
            item = dict(record)
            item["resolution"] = "excluded_quote_or_profile_page"
            item["resolution_reason"] = (
                "Stock quote/profile page, not an individual news article."
            )
            excluded.append(item)
        elif url:
            duplicate_groups[url].append(record)
        else:
            item = dict(record)
            item["resolution"] = "unresolved_missing_url"
            excluded.append(item)

    # Preserve one copy of each duplicate article as market-wide context.
    for url, records in duplicate_groups.items():
        if len(records) > 1:
            item = dict(records[0])
            item["news_type"] = "market_news"
            item["resolution"] = "kept_once_as_market_news"
            item["resolution_reason"] = (
                "The same market-wide article appeared under multiple tickers. "
                "Retained once and excluded from company-specific sentiment."
            )
            item["associated_tickers"] = sorted({
                str(r.get("ticker"))
                for r in records
                if r.get("ticker")
            })
            market_news.append(item)

        else:
            item = dict(records[0])
            item["resolution"] = "requires_manual_review"
            excluded.append(item)

    # Add clear classification labels to the retained candidate records.
    for record in final_candidates:
        record["news_type"] = "unclassified_company_news_candidate"

    report = {
        "original_candidate_records": len(candidates),
        "manual_review_records": len(review),
        "final_company_news_candidates": len(final_candidates),
        "market_news_records": len(market_news),
        "excluded_quote_profile_records": len(excluded),
        "unresolved_records": sum(
            1 for r in excluded
            if r.get("resolution") == "requires_manual_review"
            or r.get("resolution") == "unresolved_missing_url"
        ),
        "note": (
            "Company-news candidates are not yet fully classified or "
            "sentiment-scored. Market news is kept separately."
        )
    }

    save_json(OUTPUT_CANDIDATES, final_candidates)
    save_json(OUTPUT_MARKET, market_news)
    save_json(OUTPUT_EXCLUDED, excluded)
    save_json(OUTPUT_REPORT, report)

    print("\nFINALIZATION RESULTS")
    print("-" * 50)

    for key, value in report.items():
        print(f"{key}: {value}")

    print("\nSaved:")
    print(OUTPUT_CANDIDATES.name)
    print(OUTPUT_MARKET.name)
    print(OUTPUT_EXCLUDED.name)
    print(OUTPUT_REPORT.name)

    print("\nEXA NEWS FINALIZATION COMPLETE.")


if __name__ == "__main__":
    main()
