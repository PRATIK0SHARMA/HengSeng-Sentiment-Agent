
import pandas as pd

PATH = "data/processed/daily_aligned_dataset.csv"

df = pd.read_csv(PATH, dtype={"ticker": str})

# Keep rows with at least one sentiment source
# and an available next-trading-day target.
usable = df[
    (
        (df["social_count"] > 0) |
        (df["news_count"] > 0)
    ) &
    df["next_return_pct"].notna()
].copy()

usable["next_direction"] = usable["next_return_pct"].apply(
    lambda x: "UP" if x > 0 else "DOWN" if x < 0 else "FLAT"
)

print("=" * 75)
print("PREDICTION SAMPLE AUDIT")
print("=" * 75)

print("Usable observations:", len(usable))
print("Unique tickers:", usable["ticker"].nunique())

print("\nObservations by exchange:")
print(usable.groupby("exchange").size().to_string())

print("\nObservations by ticker:")
print(usable.groupby("ticker").size().to_string())

print("\nNext-day direction distribution:")
print(usable["next_direction"].value_counts().to_string())

print("\nNext-day return statistics:")
print(usable["next_return_pct"].describe().round(3).to_string())

print("\nSignal availability:")
print("Social only:", (
    (usable["social_count"] > 0) &
    (usable["news_count"] == 0)
).sum())

print("News only:", (
    (usable["social_count"] == 0) &
    (usable["news_count"] > 0)
).sum())

print("Both sources:", (
    (usable["social_count"] > 0) &
    (usable["news_count"] > 0)
).sum())

print("\nSample observations:")
print(
    usable[
        [
            "date", "exchange", "ticker",
            "social_count", "social_sentiment_score",
            "news_count", "news_sentiment_score",
            "next_return_pct", "next_direction"
        ]
    ].to_string(index=False)
)

print("\nPREDICTION SAMPLE AUDIT COMPLETE")
