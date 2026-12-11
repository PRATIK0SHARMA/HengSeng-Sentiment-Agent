
import json

FILES = {
    "SOCIAL": "data/processed/social_sentiment_results.json",
    "NEWS": "data/processed/news_sentiment_results.json"
}

for name, path in FILES.items():
    print("\n" + "=" * 80)
    print(name, "FIELDS")
    print("=" * 80)

    with open(path, "r", encoding="utf-8") as file:
        data = json.load(file)

    if isinstance(data, dict):
        print("Top-level keys:", list(data.keys()))
        records = data.get("records", [])
    elif isinstance(data, list):
        records = data
    else:
        records = []

    print("Record count:", len(records))

    if records:
        print("\nFirst record fields:")
        for key, value in records[0].items():
            preview = str(value).replace("\n", " ")
            print(f"{key}: {preview[:180]}")
