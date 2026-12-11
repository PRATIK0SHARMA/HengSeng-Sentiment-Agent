
import pandas as pd
import numpy as np

INPUT_PATH = "data/processed/daily_aligned_dataset.csv"
OUTPUT_PATH = "data/processed/prediction_features.csv"

df = pd.read_csv(INPUT_PATH, dtype={"ticker": str})

# Keep observations that have at least one signal
# and a valid next-session return.
df = df[
    ((df["social_count"] > 0) | (df["news_count"] > 0))
    & df["next_return_pct"].notna()
].copy()

# Target: next-session price direction
df["target_direction"] = np.where(
    df["next_return_pct"] > 0,
    1,
    np.where(df["next_return_pct"] < 0, 0, np.nan)
)

# Social features
df["social_positive_ratio"] = (
    df["social_positive"] / df["social_count"].replace(0, np.nan)
)
df["social_negative_ratio"] = (
    df["social_negative"] / df["social_count"].replace(0, np.nan)
)
df["social_neutral_ratio"] = (
    df["social_neutral"] / df["social_count"].replace(0, np.nan)
)

# News features
df["news_positive_ratio"] = (
    df["news_positive"] / df["news_count"].replace(0, np.nan)
)
df["news_negative_ratio"] = (
    df["news_negative"] / df["news_count"].replace(0, np.nan)
)
df["news_neutral_ratio"] = (
    df["news_neutral"] / df["news_count"].replace(0, np.nan)
)

# Source availability
df["social_available"] = (df["social_count"] > 0).astype(int)
df["news_available"] = (df["news_count"] > 0).astype(int)

# Log volume features reduce the impact of very large counts
df["social_log_count"] = np.log1p(df["social_count"])
df["news_log_count"] = np.log1p(df["news_count"])

# Retain the original sentiment scores and confidence values.
# Missing scores remain missing; they are NOT replaced with zero.

# Remove flat-return observations from directional classification.
df = df[df["target_direction"].notna()].copy()
df["target_direction"] = df["target_direction"].astype(int)

df.to_csv(OUTPUT_PATH, index=False)

print("=" * 70)
print("PREDICTION FEATURE DATASET")
print("=" * 70)

print("Rows:", len(df))
print("Tickers:", df["ticker"].nunique())
print("UP observations:", (df["target_direction"] == 1).sum())
print("DOWN observations:", (df["target_direction"] == 0).sum())

print("\nNew feature columns:")
new_columns = [
    "social_positive_ratio",
    "social_negative_ratio",
    "social_neutral_ratio",
    "news_positive_ratio",
    "news_negative_ratio",
    "news_neutral_ratio",
    "social_available",
    "news_available",
    "social_log_count",
    "news_log_count",
]

for col in new_columns:
    print(col)

print("\nMissing values in new features:")
print(df[new_columns].isna().sum().to_string())

print("\nSaved:", OUTPUT_PATH)
print("FEATURE ENGINEERING COMPLETE")
