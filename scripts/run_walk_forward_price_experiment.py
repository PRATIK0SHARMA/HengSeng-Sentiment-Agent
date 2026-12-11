
import json
import numpy as np
import pandas as pd

from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

INPUT_PATH = "data/processed/prediction_features.csv"
PRICE_PATH = "data/raw/prices/all_prices.csv"

OUTPUT_PATH = "data/processed/walk_forward_predictions.csv"
METRICS_PATH = "data/processed/walk_forward_metrics.json"

# ---------------------------------------------------------
# 1. LOAD DATA
# ---------------------------------------------------------

df = pd.read_csv(INPUT_PATH, dtype={"ticker": str})
prices = pd.read_csv(PRICE_PATH, dtype={"ticker": str})

df["date"] = pd.to_datetime(df["date"])
df["target_date"] = pd.to_datetime(df["target_date"])
prices["date"] = pd.to_datetime(prices["date"])

df["ticker"] = df["ticker"].str.zfill(4)
prices["ticker"] = prices["ticker"].str.zfill(4)

# ---------------------------------------------------------
# 2. CREATE CURRENT-SESSION PRICE FEATURES
# ---------------------------------------------------------

prices = prices.sort_values(["ticker", "date"]).copy()

prices["previous_close"] = (
    prices.groupby("ticker")["close"].shift(1)
)

prices["daily_return_pct"] = (
    prices["close"] / prices["previous_close"] - 1
) * 100

prices["intraday_range_pct"] = (
    (prices["high"] - prices["low"]) / prices["close"]
) * 100

prices["open_close_return_pct"] = (
    (prices["close"] / prices["open"] - 1) * 100
)

prices["log_volume"] = np.log1p(
    prices["volume"].clip(lower=0)
)

price_features = prices[
    [
        "date",
        "ticker",
        "daily_return_pct",
        "intraday_range_pct",
        "open_close_return_pct",
        "log_volume",
    ]
]

df = df.merge(
    price_features,
    on=["date", "ticker"],
    how="left",
    validate="one_to_one"
)

# ---------------------------------------------------------
# 3. DEFINE FEATURES AND TARGET
# ---------------------------------------------------------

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

    "daily_return_pct",
    "intraday_range_pct",
    "open_close_return_pct",
    "log_volume",
]

target_column = "next_return_pct"

# Remove rows without a valid target.
df = df.dropna(subset=[target_column]).copy()

# ---------------------------------------------------------
# 4. CHRONOLOGICAL WALK-FORWARD VALIDATION
# ---------------------------------------------------------

dates = sorted(df["date"].unique())

split_index = max(1, int(len(dates) * 0.70))

test_dates = dates[split_index:]

if not test_dates:
    raise ValueError("Not enough dates for walk-forward testing.")

all_predictions = []

for test_date in test_dates:

    train = df[df["date"] < test_date].copy()
    test = df[df["date"] == test_date].copy()

    if len(train) < 10 or test.empty:
        print("Skipping date:", test_date)
        continue

    X_train = train[feature_columns]
    y_train = train[target_column]

    X_test = test[feature_columns]

    model = Pipeline([
        (
            "imputer",
            SimpleImputer(strategy="median", add_indicator=True)
        ),
        ("scaler", StandardScaler()),
        ("regressor", Ridge(alpha=10.0)),
    ])

    model.fit(X_train, y_train)

    predicted_returns = model.predict(X_test)

    for index, (_, row) in enumerate(test.iterrows()):

        predicted_return = float(predicted_returns[index])

        current_close = float(row["close"])
        actual_next_close = float(row["next_close"])

        predicted_next_close = (
            current_close * (1 + predicted_return / 100)
        )

        actual_return = float(row[target_column])

        all_predictions.append({
            "date": row["date"].strftime("%Y-%m-%d"),
            "target_date": row["target_date"].strftime("%Y-%m-%d"),
            "ticker": row["ticker"],
            "company": row["company"],

            "current_close": current_close,
            "actual_next_close": actual_next_close,
            "predicted_next_close": predicted_next_close,

            "actual_return_pct": actual_return,
            "predicted_return_pct": predicted_return,

            # Previous-close baseline: predict zero return.
            "baseline_predicted_next_close": current_close,

            "actual_direction": (
                "UP" if actual_return > 0 else "DOWN"
            ),

            "predicted_direction": (
                "UP" if predicted_return > 0 else "DOWN"
            ),
        })

# ---------------------------------------------------------
# 5. SAVE PREDICTIONS
# ---------------------------------------------------------

results = pd.DataFrame(all_predictions)

if results.empty:
    raise ValueError("No walk-forward predictions were generated.")

results.to_csv(OUTPUT_PATH, index=False)

# ---------------------------------------------------------
# 6. EVALUATE REGRESSION PERFORMANCE
# ---------------------------------------------------------

actual_returns = results["actual_return_pct"]
predicted_returns = results["predicted_return_pct"]

baseline_returns = np.zeros(len(results))

model_return_mae = mean_absolute_error(
    actual_returns, predicted_returns
)

model_return_rmse = np.sqrt(
    mean_squared_error(actual_returns, predicted_returns)
)

baseline_return_mae = mean_absolute_error(
    actual_returns, baseline_returns
)

baseline_return_rmse = np.sqrt(
    mean_squared_error(actual_returns, baseline_returns)
)

# Price percentage error is comparable across different stocks.
model_price_errors = (
    abs(
        results["predicted_next_close"]
        - results["actual_next_close"]
    )
    / results["actual_next_close"]
) * 100

baseline_price_errors = (
    abs(
        results["baseline_predicted_next_close"]
        - results["actual_next_close"]
    )
    / results["actual_next_close"]
) * 100

direction_accuracy = (
    results["actual_direction"]
    == results["predicted_direction"]
).mean()

metrics = {
    "observations": len(df),
    "walk_forward_predictions": len(results),
    "test_dates": [
        date.strftime("%Y-%m-%d") for date in test_dates
    ],

    "model_return_mae_percentage_points": float(model_return_mae),
    "model_return_rmse_percentage_points": float(model_return_rmse),

    "baseline_return_mae_percentage_points": float(baseline_return_mae),
    "baseline_return_rmse_percentage_points": float(baseline_return_rmse),

    "model_price_mape_percent": float(model_price_errors.mean()),
    "baseline_price_mape_percent": float(baseline_price_errors.mean()),

    "model_direction_accuracy": float(direction_accuracy),
}

with open(METRICS_PATH, "w", encoding="utf-8") as file:
    json.dump(metrics, file, indent=4)

# ---------------------------------------------------------
# 7. DISPLAY RESULTS
# ---------------------------------------------------------

print("=" * 70)
print("WALK-FORWARD PRICE PREDICTION RESULTS")
print("=" * 70)

print("Total observations:", len(df))
print("Walk-forward predictions:", len(results))
print("Number of test dates:", len(test_dates))

print("\nTest dates:")
for date in test_dates:
    print(date.strftime("%Y-%m-%d"))

print("\nREGRESSION METRICS")
print("-" * 70)

print("Ridge return MAE:", round(model_return_mae, 4))
print("Ridge return RMSE:", round(model_return_rmse, 4))

print("Previous-close return MAE:", round(baseline_return_mae, 4))
print("Previous-close return RMSE:", round(baseline_return_rmse, 4))

print("\nPRICE ERROR")
print("-" * 70)

print("Ridge price MAPE:", round(model_price_errors.mean(), 4), "%")
print("Previous-close price MAPE:", round(baseline_price_errors.mean(), 4), "%")

print("\nDIRECTIONAL ACCURACY")
print("-" * 70)

print("Ridge direction accuracy:", round(direction_accuracy * 100, 2), "%")

print("\nPER-STOCK RESULTS")
print("-" * 70)

results["absolute_price_error"] = abs(
    results["predicted_next_close"] - results["actual_next_close"]
)

per_ticker = results.groupby("ticker").agg(
    predictions=("ticker", "size"),
    price_MAE=("absolute_price_error", "mean"),
    direction_accuracy=(
        "actual_direction",
        lambda actual: (
            actual.values
            == results.loc[actual.index, "predicted_direction"].values
        ).mean()
    ),
)

print(per_ticker.round(4).to_string())

print("\nSAMPLE PREDICTIONS")
print("-" * 70)

print(
    results[
        [
            "date",
            "ticker",
            "actual_next_close",
            "predicted_next_close",
            "actual_return_pct",
            "predicted_return_pct",
        ]
    ].round(4).to_string(index=False)
)

print("\nSaved predictions:", OUTPUT_PATH)
print("Saved metrics:", METRICS_PATH)

print("\nWALK-FORWARD EXPERIMENT COMPLETE")
