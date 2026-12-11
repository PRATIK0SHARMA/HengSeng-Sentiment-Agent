
import pandas as pd

PATH = "data/processed/daily_aligned_dataset.csv"

df = pd.read_csv(
    PATH,
    dtype={"ticker": str}
)

signal_rows = df[
    (df["social_count"] > 0) |
    (df["news_count"] > 0)
].copy()

columns = [
    "date",
    "exchange",
    "ticker",
    "company",
    "close",
    "social_count",
    "social_positive",
    "social_neutral",
    "social_negative",
    "social_sentiment_score",
    "social_sources",
    "news_count",
    "news_positive",
    "news_neutral",
    "news_negative",
    "news_sentiment_score",
    "next_close",
    "next_return_pct"
]

print("=" * 100)
print("ALIGNED SIGNAL ROWS")
print("=" * 100)

print("Total signal rows:", len(signal_rows))

print("\nSignal rows by exchange:")
print(
    signal_rows.groupby("exchange").size().to_string()
)

print("\nSignal rows by ticker:")
print(
    signal_rows.groupby("ticker").size().to_string()
)

print("\nDetailed signal rows:")
print(
    signal_rows[columns].to_string(
        index=False,
        max_rows=100
    )
)

print("\nMissing target rows:")
print(
    signal_rows["next_close"].isna().sum()
)

print("\nRows with both social and news:")
print(
    (
        (signal_rows["social_count"] > 0) &
        (signal_rows["news_count"] > 0)
    ).sum()
)

print("\nINSPECTION COMPLETE")
