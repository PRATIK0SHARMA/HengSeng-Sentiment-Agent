
import json
from pathlib import Path

path = Path("data/processed/exa_sentiment_candidates_clean.json")

with open(path, "r", encoding="utf-8") as file:
    news = json.load(file)

print("=" * 70)
print("EXA NEWS JSON STRUCTURE")
print("=" * 70)

print("Top-level type:", type(news).__name__)

if isinstance(news, dict):
    print("Top-level keys:", list(news.keys()))

    for key, value in news.items():
        print(f"\nKEY: {key}")
        print("Value type:", type(value).__name__)

        if isinstance(value, list):
            print("Number of items:", len(value))

            if value:
                print("First item:")
                print(json.dumps(
                    value[0],
                    ensure_ascii=False,
                    indent=2
                )[:2500])

        elif isinstance(value, dict):
            print("Nested keys:", list(value.keys()))

        else:
            print("Value:", str(value)[:500])

elif isinstance(news, list):
    print("Number of records:", len(news))

    if news:
        print("First record:")
        print(json.dumps(
            news[0],
            ensure_ascii=False,
            indent=2
        )[:2500])

else:
    print("Unexpected JSON structure:", str(news)[:1000])

print("\nINSPECTION COMPLETED")
