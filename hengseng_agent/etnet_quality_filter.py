
import json
import re
from pathlib import Path
from collections import Counter

INPUT_FILE = Path("data/raw/news/etnet_all_latest.json")
OUTPUT_DIR = Path("data/processed")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Company aliases help detect names that differ from assets.csv.
ALIASES = {
    "0700": ["tencent", "tencent holdings", "騰訊"],
    "9988": ["alibaba", "alibaba group", "阿里巴巴"],
    "0005": ["hsbc", "hsbc holdings", "匯豐"],
    "1299": ["aia", "aia group"],
    "3690": ["meituan", "美團"],
}


def normalize_code(value):
    """Normalize 00700, 0700 and 700 to the same numeric code."""
    return str(value).strip().lstrip("0") or "0"


def find_explicit_mentions(record):
    text = (
        record.get("title", "") + " " +
        record.get("text", "")
    ).lower()

    matches = []

    for ticker, aliases in ALIASES.items():
        # Match company names and aliases.
        name_found = any(
            re.search(
                rf"(?<![a-z]){re.escape(alias.lower())}(?![a-z])",
                text
            )
            for alias in aliases
        )

        # Match padded and unpadded numeric HK stock codes.
        code = normalize_code(ticker)

        code_found = False

        if len(code) >= 3:
            code_pattern = (
                rf"(?<!\d)0*{re.escape(code)}(?!\d)"
            )
            code_found = bool(re.search(code_pattern, text))

        if name_found or code_found:
            matches.append(ticker)

    return matches


def main():
    print("\n========== ET NET QUALITY FILTER ==========")

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        records = json.load(f)

    sentiment_candidates = []
    market_activity = []
    factual_records = []
    review_records = []
    rejected_records = []

    for record in records:
        text = (record.get("text") or "").strip()

        if not text:
            rejected_records.append(record)
            continue

        matches = find_explicit_mentions(record)

        record["matched_tickers"] = matches

        category = record.get("category", "")

        # Block trades are market activity, not ordinary news sentiment.
        if category == "blocktrade":
            market_activity.append(record)
            continue

        # Research and related news can be sentiment inputs,
        # but only when an asset is explicitly mentioned.
        if category in ("research", "related"):
            if matches:
                sentiment_candidates.append(record)
            else:
                review_records.append(record)
            continue

        # Corporate announcements and results are retained separately.
        if category in ("corporate", "result", "sdi"):
            factual_records.append(record)
            continue

        review_records.append(record)

    # Save outputs.
    outputs = {
        "etnet_sentiment_candidates.json": sentiment_candidates,
        "etnet_market_activity.json": market_activity,
        "etnet_factual_records.json": factual_records,
        "etnet_unmatched_review.json": review_records,
        "etnet_records_without_text.json": rejected_records,
    }

    for filename, data in outputs.items():
        path = OUTPUT_DIR / filename

        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        print(f"\nSaved: {path}")
        print("Records:", len(data))

    print("\n========== SENTIMENT CANDIDATE COVERAGE ==========")

    ticker_counts = Counter()

    for record in sentiment_candidates:
        for ticker in record["matched_tickers"]:
            ticker_counts[ticker] += 1

    for ticker in ["0700", "9988", "0005", "1299", "3690"]:
        print(f"{ticker}: {ticker_counts[ticker]}")

    print("\n========== CATEGORY BREAKDOWN ==========")

    category_counts = Counter(
        record.get("category", "unknown")
        for record in sentiment_candidates
    )

    for category, count in sorted(category_counts.items()):
        print(f"{category}: {count}")

    print("\n========== FILTER SUMMARY ==========")
    print("Original records:", len(records))
    print("Sentiment candidates:", len(sentiment_candidates))
    print("Market activity:", len(market_activity))
    print("Factual records:", len(factual_records))
    print("Needs manual review:", len(review_records))
    print("Missing text:", len(rejected_records))

    print("\n========== COMPLETED ==========")


if __name__ == "__main__":
    main()
