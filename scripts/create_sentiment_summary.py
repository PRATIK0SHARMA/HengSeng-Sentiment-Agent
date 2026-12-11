
import json
import csv
from pathlib import Path
from collections import defaultdict

INPUT_FILE = Path("data/processed/social_sentiment_results.json")
OUTPUT_DIR = Path("data/processed")

LOW_CONFIDENCE_THRESHOLD = 0.60

def calculate_summary(records):
    total = len(records)

    counts = {
        "positive": 0,
        "neutral": 0,
        "negative": 0
    }

    for record in records:
        label = record.get("sentiment_label", "").lower()
        if label in counts:
            counts[label] += 1

    positive = counts["positive"]
    neutral = counts["neutral"]
    negative = counts["negative"]

    score = (positive - negative) / total if total else 0

    return {
        "total_records": total,
        "positive": positive,
        "neutral": neutral,
        "negative": negative,
        "positive_pct": round(positive / total * 100, 2) if total else 0,
        "neutral_pct": round(neutral / total * 100, 2) if total else 0,
        "negative_pct": round(negative / total * 100, 2) if total else 0,
        "sentiment_score": round(score, 4),
    }


def main():
    print("=" * 70)
    print("TICKER-WISE SOCIAL SENTIMENT SUMMARY")
    print("=" * 70)

    if not INPUT_FILE.exists():
        print(f"ERROR: Input file not found: {INPUT_FILE}")
        return

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        records = json.load(file)

    print(f"Records loaded: {len(records)}")

    ticker_groups = defaultdict(list)
    source_groups = defaultdict(list)

    for record in records:
        ticker = str(record.get("ticker") or "UNKNOWN")
        source = record.get("source") or "UNKNOWN"

        ticker_groups[ticker].append(record)
        source_groups[(ticker, source)].append(record)

    ticker_summaries = []
    source_summaries = []

    for ticker, group in sorted(ticker_groups.items()):
        first = group[0]

        high_confidence = [
            r for r in group
            if r.get("sentiment_status") == "classified"
        ]

        low_confidence = [
            r for r in group
            if r.get("sentiment_status") != "classified"
        ]

        all_summary = calculate_summary(group)
        high_summary = calculate_summary(high_confidence)

        result = {
            "ticker": ticker,
            "company": first.get("company"),
            "exchange": first.get("exchange"),
            **all_summary,
            "high_confidence_records": len(high_confidence),
            "low_confidence_records": len(low_confidence),
            "high_confidence_sentiment_score": high_summary["sentiment_score"],
            "high_confidence_positive": high_summary["positive"],
            "high_confidence_neutral": high_summary["neutral"],
            "high_confidence_negative": high_summary["negative"],
        }

        ticker_summaries.append(result)

    for (ticker, source), group in sorted(source_groups.items()):
        first = group[0]

        high_confidence = [
            r for r in group
            if r.get("sentiment_status") == "classified"
        ]

        result = {
            "ticker": ticker,
            "company": first.get("company"),
            "exchange": first.get("exchange"),
            "source": source,
            **calculate_summary(group),
            "high_confidence_records": len(high_confidence),
            "low_confidence_records": len(group) - len(high_confidence),
            "high_confidence_sentiment_score": calculate_summary(
                high_confidence
            )["sentiment_score"],
        }

        source_summaries.append(result)

    # Save ticker-wise JSON
    ticker_json = OUTPUT_DIR / "sentiment_ticker_summary.json"
    with open(ticker_json, "w", encoding="utf-8") as file:
        json.dump(ticker_summaries, file, ensure_ascii=False, indent=2)

    # Save ticker-wise CSV
    ticker_csv = OUTPUT_DIR / "sentiment_ticker_summary.csv"
    if ticker_summaries:
        with open(ticker_csv, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=list(ticker_summaries[0].keys())
            )
            writer.writeheader()
            writer.writerows(ticker_summaries)

    # Save ticker-and-source JSON
    source_json = OUTPUT_DIR / "sentiment_source_summary.json"
    with open(source_json, "w", encoding="utf-8") as file:
        json.dump(source_summaries, file, ensure_ascii=False, indent=2)

    # Save ticker-and-source CSV
    source_csv = OUTPUT_DIR / "sentiment_source_summary.csv"
    if source_summaries:
        with open(source_csv, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=list(source_summaries[0].keys())
            )
            writer.writeheader()
            writer.writerows(source_summaries)

    print("\nTICKER-WISE SENTIMENT")
    print("-" * 70)

    for item in ticker_summaries:
        print(
            f"{item['ticker']} | {item['exchange']} | "
            f"Records: {item['total_records']} | "
            f"+ {item['positive']} | "
            f"= {item['neutral']} | "
            f"- {item['negative']} | "
            f"Score: {item['sentiment_score']:+.4f} | "
            f"High confidence: {item['high_confidence_records']}"
        )

    print("\nSOURCE-WISE BREAKDOWN")
    print("-" * 70)

    for item in source_summaries:
        print(
            f"{item['ticker']} | {item['source']} | "
            f"Total: {item['total_records']} | "
            f"+ {item['positive']} | "
            f"= {item['neutral']} | "
            f"- {item['negative']} | "
            f"Score: {item['sentiment_score']:+.4f}"
        )

    print("\nFILES CREATED:")
    print(ticker_json)
    print(ticker_csv)
    print(source_json)
    print(source_csv)

    print("\nSUMMARY GENERATION COMPLETED")


if __name__ == "__main__":
    main()
