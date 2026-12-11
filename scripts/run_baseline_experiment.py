
import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix
)

PATH = "data/processed/daily_aligned_dataset.csv"

df = pd.read_csv(PATH, dtype={"ticker": str})

# Keep observations with at least one signal and a known target.
df = df[
    (
        (df["social_count"] > 0) |
        (df["news_count"] > 0)
    ) &
    df["next_return_pct"].notna()
].copy()

df["date"] = pd.to_datetime(df["date"])

df["actual"] = df["next_return_pct"].apply(
    lambda x: "UP" if x > 0 else "DOWN" if x < 0 else "FLAT"
)

# This experiment evaluates UP/DOWN only.
df = df[df["actual"].isin(["UP", "DOWN"])].copy()

# Use unique dates to make a chronological split.
dates = sorted(df["date"].unique())

split_index = max(1, int(len(dates) * 0.70))

if split_index >= len(dates):
    raise ValueError("Not enough distinct dates for a chronological split.")

train_dates = dates[:split_index]
test_dates = dates[split_index:]

train = df[df["date"].isin(train_dates)].copy()
test = df[df["date"].isin(test_dates)].copy()

if train.empty or test.empty:
    raise ValueError("Training or testing set is empty.")

# Training-period majority direction.
majority_direction = train["actual"].mode().iloc[0]

# Baseline 1: majority direction.
test["majority_prediction"] = majority_direction

# Baseline 2: transparent sentiment rule.
def sentiment_prediction(row):
    scores = []

    for column in [
        "social_sentiment_score",
        "news_sentiment_score"
    ]:
        value = row[column]

        if pd.notna(value):
            scores.append(float(value))

    if not scores:
        return majority_direction

    score = sum(scores) / len(scores)

    if score > 0:
        return "UP"

    if score < 0:
        return "DOWN"

    return majority_direction


test["sentiment_prediction"] = test.apply(
    sentiment_prediction,
    axis=1
)


def report(name, actual, predicted):
    print("\n" + "=" * 70)
    print(name)
    print("=" * 70)

    print("Accuracy:", round(
        accuracy_score(actual, predicted), 4
    ))

    print("Balanced accuracy:", round(
        balanced_accuracy_score(actual, predicted), 4
    ))

    print("\nConfusion matrix (DOWN, UP):")
    print(confusion_matrix(
        actual,
        predicted,
        labels=["DOWN", "UP"]
    ))

    print("\nClassification report:")
    print(classification_report(
        actual,
        predicted,
        labels=["DOWN", "UP"],
        zero_division=0
    ))


print("=" * 70)
print("CHRONOLOGICAL BASELINE EXPERIMENT")
print("=" * 70)

print("Total observations:", len(df))
print("Training observations:", len(train))
print("Testing observations:", len(test))
print("Training dates:", train_dates[0], "to", train_dates[-1])
print("Testing dates:", test_dates[0], "to", test_dates[-1])
print("Training majority direction:", majority_direction)

report(
    "BASELINE 1: TRAINING MAJORITY",
    test["actual"],
    test["majority_prediction"]
)

report(
    "BASELINE 2: SENTIMENT RULE",
    test["actual"],
    test["sentiment_prediction"]
)

print("\nTEST PREDICTIONS:")
print(
    test[
        [
            "date",
            "ticker",
            "social_sentiment_score",
            "news_sentiment_score",
            "actual",
            "majority_prediction",
            "sentiment_prediction"
        ]
    ].to_string(index=False)
)

print("\nBASELINE EXPERIMENT COMPLETE")
