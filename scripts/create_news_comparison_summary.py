
import json
from collections import defaultdict, Counter

INPUT_PATH = "data/processed/news_title_comparison.json"
OUTPUT_PATH = "data/processed/news_comparison_summary.json"

with open(INPUT_PATH, "r", encoding="utf-8") as file:
    records = json.load(file)

groups = defaultdict(list)

for record in records:
    groups[str(record.get("ticker"))].append(record)

summary = []

print("=" * 90)
print("NEWS SENTIMENT COMPARISON BY TICKER")
print("=" * 90)

for ticker, items in sorted(groups.items()):
    full_counts = Counter(
        item["full_article_sentiment"] for item in items
    )
    headline_counts = Counter(
        item["headline_sentiment"] for item in items
    )

    matching = sum(item["labels_agree"] for item in items)

    full_score = (
        full_counts["positive"] - full_counts["negative"]
    ) / len(items)

    headline_score = (
        headline_counts["positive"] - headline_counts["negative"]
    ) / len(items)

    result = {
        "ticker": ticker,
        "company": items[0].get("company"),
        "article_count": len(items),
        "full_article": {
            "positive": full_counts["positive"],
            "neutral": full_counts["neutral"],
            "negative": full_counts["negative"],
            "sentiment_score": round(full_score, 4)
        },
        "headline": {
            "positive": headline_counts["positive"],
            "neutral": headline_counts["neutral"],
            "negative": headline_counts["negative"],
            "sentiment_score": round(headline_score, 4)
        },
        "matching_predictions": matching,
        "agreement_rate": round(matching / len(items), 4)
    }

    summary.append(result)

    print(f"\n{ticker} - {result['company']}")
    print("Articles:", len(items))

    print(
        "Full article: "
        f"+{full_counts['positive']} "
        f"={full_counts['neutral']} "
        f"-{full_counts['negative']} "
        f"| Score: {full_score:+.4f}"
    )

    print(
        "Headline:     "
        f"+{headline_counts['positive']} "
        f"={headline_counts['neutral']} "
        f"-{headline_counts['negative']} "
        f"| Score: {headline_score:+.4f}"
    )

    print(
        f"Agreement: {matching}/{len(items)} "
        f"({matching / len(items) * 100:.1f}%)"
    )

with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
    json.dump(summary, file, ensure_ascii=False, indent=2)

print("\n" + "=" * 90)
print("Saved:", OUTPUT_PATH)
print("TICKER-WISE COMPARISON COMPLETE")
print("=" * 90)
