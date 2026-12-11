
import json
import pandas as pd
from pathlib import Path

print("=" * 70)
print("DAY 5 - INPUT DATA INSPECTION")
print("=" * 70)

# 1. Historical prices
price_file = Path("data/raw/prices/all_prices.csv")

print("\n1. PRICE DATA")
print("-" * 70)

if price_file.exists():
    prices = pd.read_csv(price_file, dtype={"ticker": str})
    print("File:", price_file)
    print("Rows:", len(prices))
    print("Columns:", list(prices.columns))
    print("\nSample:")
    print(prices.head(3).to_string(index=False))
    print("\nDate range:")
    for col in ["date", "Date", "datetime"]:
        if col in prices.columns:
            dates = pd.to_datetime(prices[col], errors="coerce")
            print("Column:", col)
            print("Earliest:", dates.min())
            print("Latest:", dates.max())
            break
else:
    print("PRICE FILE NOT FOUND:", price_file)

# 2. Social sentiment
social_file = Path("data/processed/social_sentiment_results.json")

print("\n2. SOCIAL SENTIMENT DATA")
print("-" * 70)

if social_file.exists():
    with open(social_file, "r", encoding="utf-8") as f:
        social = json.load(f)

    print("Records:", len(social))
    if social:
        print("Fields:", list(social[0].keys()))
        print("\nSample:")
        print(json.dumps(social[0], ensure_ascii=False, indent=2)[:1800])
else:
    print("SOCIAL FILE NOT FOUND:", social_file)

# 3. News candidates
news_file = Path("data/processed/exa_sentiment_candidates_clean.json")

print("\n3. EXA NEWS DATA")
print("-" * 70)

if news_file.exists():
    with open(news_file, "r", encoding="utf-8") as f:
        news = json.load(f)

    print("Records:", len(news))
    if news:
        print("Fields:", list(news[0].keys()))
        print("\nSample:")
        print(json.dumps(news[0], ensure_ascii=False, indent=2)[:1800])
else:
    print("NEWS FILE NOT FOUND:", news_file)

print("\n" + "=" * 70)
print("INPUT INSPECTION COMPLETED")
print("=" * 70)
