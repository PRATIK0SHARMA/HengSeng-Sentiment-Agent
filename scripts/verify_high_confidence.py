
import json

file_path = "data/processed/sentiment_ticker_summary.json"

with open(file_path, "r", encoding="utf-8") as file:
    data = json.load(file)

print("\nHIGH-CONFIDENCE SENTIMENT SCORES")
print("=" * 75)

for item in data:
    print(
        f"{item['ticker']} | "
        f"{item['company']} | "
        f"Records: {item['high_confidence_records']} | "
        f"Score: {item['high_confidence_sentiment_score']:+.4f} | "
        f"Positive: {item['high_confidence_positive']} | "
        f"Neutral: {item['high_confidence_neutral']} | "
        f"Negative: {item['high_confidence_negative']}"
    )

print("=" * 75)
print("VERIFICATION COMPLETED")
