
import pandas as pd

PATH = "data/processed/daily_aligned_dataset.csv"

df = pd.read_csv(PATH, dtype={"ticker": str})

df = df[
    ((df["social_count"] > 0) | (df["news_count"] > 0))
    & df["next_return_pct"].notna()
].copy()

print("=" * 70)
print("PREDICTION FEATURE DIAGNOSTICS")
print("=" * 70)

print("\nTotal usable observations:", len(df))

for col in ["social_sentiment_score", "news_sentiment_score"]:
    values = df[col].dropna()

    print("\n" + "-" * 60)
    print("FEATURE:", col)
    print("Available values:", len(values))
    print("Missing values:", df[col].isna().sum())
    print("Zero scores:", (values == 0).sum())
    print("Positive scores:", (values > 0).sum())
    print("Negative scores:", (values < 0).sum())

    if len(values):
        print("\nStatistics:")
        print(values.describe().round(4))

print("\n" + "-" * 60)
print("SIGNAL COMBINATIONS")

social_present = df["social_count"] > 0
news_present = df["news_count"] > 0

print("Social only:", (social_present & ~news_present).sum())
print("News only:", (~social_present & news_present).sum())
print("Both:", (social_present & news_present).sum())

print("\nNONZERO SENTIMENT COMBINATIONS")

social_nonzero = df["social_sentiment_score"].fillna(0) != 0
news_nonzero = df["news_sentiment_score"].fillna(0) != 0

print("Social nonzero:", social_nonzero.sum())
print("News nonzero:", news_nonzero.sum())
print("Both nonzero:", (social_nonzero & news_nonzero).sum())

print("\nPREDICTION FEATURE DIAGNOSTICS COMPLETE")
