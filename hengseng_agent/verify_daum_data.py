
import json
from pathlib import Path

path = Path("data/raw/social/daum_all_latest.json")

with open(path, "r", encoding="utf-8") as file:
    records = json.load(file)

print("========== DAUM VERIFICATION ==========")
print("File exists:", path.exists())
print("Total records:", len(records))

tickers = {}

for record in records:
    ticker = record["ticker"]
    tickers[ticker] = tickers.get(ticker, 0) + 1

print("\nRecords by stock:")

for ticker, count in tickers.items():
    print(ticker, ":", count)

if records:
    print("\nSample record:")

    sample = records[0]

    for key, value in sample.items():
        print(f"{key}: {value}")

    print("\nKorean text preserved:", bool(
        any("\uac00" <= char <= "\ud7a3"
            for char in sample["body"])
    ))
