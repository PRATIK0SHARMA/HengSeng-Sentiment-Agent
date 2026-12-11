
import json
import os
import pandas as pd

from collections import defaultdict
from datetime import time
from zoneinfo import ZoneInfo


# ============================================================
# FILE PATHS
# ============================================================

PRICE_PATH = "data/raw/prices/all_prices.csv"

SOCIAL_PATH = "data/processed/social_sentiment_results.json"

NEWS_PATH = "data/processed/news_sentiment_results.json"

OUTPUT_PATH = "data/processed/daily_aligned_dataset.csv"

AUDIT_PATH = "data/processed/alignment_audit.json"


# ============================================================
# EXCHANGE SETTINGS
# ============================================================

TIMEZONES = {
    "HKEX": "Asia/Hong_Kong",
    "KRX": "Asia/Seoul"
}

# Provisional regular-session closing cutoffs
CUTOFFS = {
    "HKEX": time(16, 0),
    "KRX": time(15, 30)
}

CONFIDENCE_THRESHOLD = 0.60


# ============================================================
# LOAD DATA
# ============================================================

print("=" * 75)
print("BUILDING DAILY ALIGNED DATASET")
print("=" * 75)

prices = pd.read_csv(
    PRICE_PATH,
    dtype={"ticker": str}
)

prices["ticker"] = prices["ticker"].str.zfill(4)

prices["date"] = pd.to_datetime(
    prices["date"],
    errors="coerce"
).dt.date

prices["close"] = pd.to_numeric(
    prices["close"],
    errors="coerce"
)

prices = prices.dropna(
    subset=["date", "ticker", "close"]
).copy()

prices = prices.sort_values(
    ["ticker", "date"]
).reset_index(drop=True)


def load_records(path):
    with open(path, "r", encoding="utf-8") as file:
        data = json.load(file)

    if isinstance(data, dict):
        return data.get("records", [])

    return data if isinstance(data, list) else []


social_records = load_records(SOCIAL_PATH)
news_records = load_records(NEWS_PATH)

print("Price rows:", len(prices))
print("Social records:", len(social_records))
print("News records:", len(news_records))


# ============================================================
# BUILD TRADING CALENDAR FOR EACH TICKER
# ============================================================

trading_dates = {}

for ticker, group in prices.groupby("ticker"):
    trading_dates[ticker] = sorted(
        group["date"].dropna().unique()
    )


# ============================================================
# ASSIGN SIGNAL TO FIRST ELIGIBLE SESSION CLOSE
# ============================================================

def assign_session(record, timestamp_field):
    exchange = record.get("exchange")
    ticker = str(record.get("ticker") or "").zfill(4)
    timestamp = record.get(timestamp_field)

    if exchange not in TIMEZONES:
        return None

    if ticker not in trading_dates or not timestamp:
        return None

    try:
        dt = pd.Timestamp(timestamp)

        if dt.tzinfo is None:
            dt = dt.tz_localize("UTC")

        local_dt = dt.tz_convert(
            ZoneInfo(TIMEZONES[exchange])
        )

        local_date = local_dt.date()
        cutoff = CUTOFFS[exchange]

        sessions = trading_dates[ticker]

        # Find the first session whose closing cutoff
        # is at or after the signal publication time.
        for session_date in sessions:

            if session_date < local_date:
                continue

            if session_date == local_date:
                if local_dt.time().replace(tzinfo=None) <= cutoff:
                    return session_date
                continue

            return session_date

        # No eligible session in the available price history.
        return None

    except Exception:
        return None


# ============================================================
# AGGREGATE SENTIMENT RECORDS
# ============================================================

def aggregate_records(records, timestamp_field, dataset_name):

    grouped = defaultdict(list)

    audit = {
        "input_records": len(records),
        "assigned_records": 0,
        "unassigned_records": 0,
        "assigned_by_ticker": {}
    }

    for record in records:

        ticker = str(record.get("ticker") or "").zfill(4)
        exchange = record.get("exchange")

        session_date = assign_session(
            record,
            timestamp_field
        )

        if session_date is None:
            audit["unassigned_records"] += 1
            continue

        key = (exchange, ticker, session_date)

        grouped[key].append(record)

        audit["assigned_records"] += 1

        ticker_key = f"{exchange}_{ticker}"

        audit["assigned_by_ticker"][ticker_key] = (
            audit["assigned_by_ticker"].get(ticker_key, 0) + 1
        )

    print(f"\n{dataset_name}")
    print("Assigned:", audit["assigned_records"])
    print("Unassigned:", audit["unassigned_records"])

    return grouped, audit


social_groups, social_audit = aggregate_records(
    social_records,
    "published_at_utc",
    "SOCIAL ALIGNMENT"
)

news_groups, news_audit = aggregate_records(
    news_records,
    "published_date",
    "NEWS ALIGNMENT"
)


# ============================================================
# SENTIMENT AGGREGATION
# ============================================================

def sentiment_features(records, prefix):

    labels = [
        str(record.get("sentiment_label", "")).lower()
        for record in records
    ]

    positive = labels.count("positive")
    neutral = labels.count("neutral")
    negative = labels.count("negative")

    count = len(records)

    confidences = []

    for record in records:
        try:
            confidence = float(
                record.get("sentiment_confidence")
            )

            if pd.notna(confidence):
                confidences.append(confidence)

        except (TypeError, ValueError):
            pass

    # Neutral remains in the denominator.
    # No records means an unknown score, not zero sentiment.
    sentiment_score = (
        (positive - negative) / count
        if count > 0 else float("nan")
    )

    average_confidence = (
        sum(confidences) / len(confidences)
        if confidences else float("nan")
    )

    high_confidence_count = sum(
        confidence >= CONFIDENCE_THRESHOLD
        for confidence in confidences
    )

    return {
        f"{prefix}_count": count,
        f"{prefix}_positive": positive,
        f"{prefix}_neutral": neutral,
        f"{prefix}_negative": negative,
        f"{prefix}_sentiment_score": sentiment_score,
        f"{prefix}_avg_confidence": average_confidence,
        f"{prefix}_high_confidence_count": high_confidence_count
    }


# ============================================================
# CREATE DAILY PRICE + SENTIMENT DATASET
# ============================================================

rows = []

for _, price_row in prices.iterrows():

    exchange = price_row["exchange"]
    ticker = str(price_row["ticker"]).zfill(4)
    session_date = price_row["date"]

    key = (exchange, ticker, session_date)

    social_for_day = social_groups.get(key, [])
    news_for_day = news_groups.get(key, [])

    row = price_row.to_dict()

    row.update(
        sentiment_features(
            social_for_day,
            "social"
        )
    )

    row.update(
        sentiment_features(
            news_for_day,
            "news"
        )
    )

    social_sources = sorted({
        str(record.get("source"))
        for record in social_for_day
        if record.get("source")
    })

    row["social_unique_sources"] = len(social_sources)

    row["social_sources"] = ", ".join(social_sources)

    row["has_social_signal"] = len(social_for_day) > 0

    row["has_news_signal"] = len(news_for_day) > 0

    rows.append(row)


dataset = pd.DataFrame(rows)

dataset = dataset.sort_values(
    ["ticker", "date"]
).reset_index(drop=True)


# ============================================================
# CREATE NEXT-TRADING-DAY TARGETS
# ============================================================

dataset["target_date"] = (
    dataset.groupby("ticker")["date"].shift(-1)
)

dataset["next_close"] = (
    dataset.groupby("ticker")["close"].shift(-1)
)

dataset["next_return"] = (
    dataset["next_close"] / dataset["close"] - 1
)

dataset["next_return_pct"] = (
    dataset["next_return"] * 100
)

# The final available trading day for each ticker has
# no next-day target and cannot be used for supervised training.


# ============================================================
# SAVE OUTPUTS
# ============================================================

os.makedirs(
    os.path.dirname(OUTPUT_PATH),
    exist_ok=True
)

dataset.to_csv(
    OUTPUT_PATH,
    index=False
)

audit_output = {
    "description": (
        "Signals assigned to the first eligible exchange "
        "trading-session close. Targets represent the next "
        "available trading session."
    ),
    "cutoffs": {
        "HKEX": "16:00 Asia/Hong_Kong",
        "KRX": "15:30 Asia/Seoul"
    },
    "confidence_threshold": CONFIDENCE_THRESHOLD,
    "social": social_audit,
    "news": news_audit,
    "price_rows": len(prices),
    "aligned_rows": len(dataset),
    "rows_with_social": int(dataset["has_social_signal"].sum()),
    "rows_with_news": int(dataset["has_news_signal"].sum()),
    "rows_with_both": int(
        (
            dataset["has_social_signal"]
            & dataset["has_news_signal"]
        ).sum()
    ),
    "rows_with_next_day_target": int(
        dataset["next_close"].notna().sum()
    )
}

with open(AUDIT_PATH, "w", encoding="utf-8") as file:
    json.dump(
        audit_output,
        file,
        ensure_ascii=False,
        indent=4
    )


# ============================================================
# FINAL REPORT
# ============================================================

print("\n" + "=" * 75)
print("DATASET BUILD COMPLETE")
print("=" * 75)

print("Total aligned price rows:", len(dataset))

print(
    "Rows with social signals:",
    int(dataset["has_social_signal"].sum())
)

print(
    "Rows with news signals:",
    int(dataset["has_news_signal"].sum())
)

print(
    "Rows with both:",
    audit_output["rows_with_both"]
)

print(
    "Rows with next-day target:",
    audit_output["rows_with_next_day_target"]
)

print("\nTicker-wise coverage:")

for ticker, group in dataset.groupby("ticker"):

    print(
        f"{ticker} | "
        f"Rows: {len(group)} | "
        f"Social: {int(group['has_social_signal'].sum())} | "
        f"News: {int(group['has_news_signal'].sum())} | "
        f"Both: {int((group['has_social_signal'] & group['has_news_signal']).sum())}"
    )

print("\nSaved:")
print(OUTPUT_PATH)
print(AUDIT_PATH)

print("\nALIGNMENT COMPLETE")
