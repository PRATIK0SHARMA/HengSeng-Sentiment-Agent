
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

PATH = "data/processed/prediction_features.csv"

# Preserve leading zeros in stock tickers.
df = pd.read_csv(PATH, dtype={"ticker": str})
df["date"] = pd.to_datetime(df["date"])

# Use only information available as prediction features.
feature_columns = [
    "social_sentiment_score",
    "social_avg_confidence",
    "social_count",
    "social_positive_ratio",
    "social_negative_ratio",
    "social_neutral_ratio",
    "social_available",
    "social_log_count",
    "news_sentiment_score",
    "news_avg_confidence",
    "news_count",
    "news_positive_ratio",
    "news_negative_ratio",
    "news_neutral_ratio",
    "news_available",
    "news_log_count",
]

X = df[feature_columns].copy()
y = df["target_direction"].astype(int)

# Chronological split by unique dates.
dates = sorted(df["date"].unique())
split_index = max(1, int(len(dates) * 0.70))

train_dates = dates[:split_index]
test_dates = dates[split_index:]

train_mask = df["date"].isin(train_dates)
test_mask = df["date"].isin(test_dates)

X_train = X.loc[train_mask]
X_test = X.loc[test_mask]
y_train = y.loc[train_mask]
y_test = y.loc[test_mask]

if y_train.nunique() < 2:
    raise ValueError("Training data must contain both UP and DOWN classes.")

# Impute missing values and scale using training data only.
preprocessor = Pipeline([
    ("imputer", SimpleImputer(strategy="median")),
    ("scaler", StandardScaler()),
])

model = Pipeline([
    ("preprocessor", preprocessor),
    ("classifier", LogisticRegression(
        max_iter=1000,
        class_weight="balanced",
        random_state=42
    )),
])

model.fit(X_train, y_train)

predictions = model.predict(X_test)

# Majority-class baseline using training labels only.
majority_class = y_train.mode().iloc[0]
majority_predictions = [majority_class] * len(y_test)

def evaluate(name, actual, predicted):
    print("\n" + "=" * 65)
    print(name)
    print("=" * 65)
    print("Accuracy:", round(accuracy_score(actual, predicted), 4))
    print(
        "Balanced accuracy:",
        round(balanced_accuracy_score(actual, predicted), 4)
    )
    print("\nConfusion matrix (DOWN=0, UP=1):")
    print(confusion_matrix(actual, predicted, labels=[0, 1]))
    print("\nClassification report:")
    print(classification_report(
        actual,
        predicted,
        labels=[0, 1],
        target_names=["DOWN", "UP"],
        zero_division=0
    ))

print("=" * 65)
print("LOGISTIC REGRESSION EXPERIMENT")
print("=" * 65)
print("Total observations:", len(df))
print("Training observations:", len(X_train))
print("Testing observations:", len(X_test))
print("Training dates:", train_dates[0], "to", train_dates[-1])
print("Testing dates:", test_dates[0], "to", test_dates[-1])
print("Training majority class:", "UP" if majority_class == 1 else "DOWN")

evaluate("MAJORITY BASELINE", y_test, majority_predictions)
evaluate("LOGISTIC REGRESSION", y_test, predictions)

print("\nTEST PREDICTIONS:")
results = df.loc[test_mask, ["date", "ticker", "company"]].copy()
results["actual"] = y_test.map({0: "DOWN", 1: "UP"}).values
results["predicted"] = pd.Series(predictions, index=results.index).map(
    {0: "DOWN", 1: "UP"}
)
results["probability_up"] = model.predict_proba(X_test)[:, 1]

print(results.to_string(index=False))

print("\nLOGISTIC REGRESSION EXPERIMENT COMPLETE")
