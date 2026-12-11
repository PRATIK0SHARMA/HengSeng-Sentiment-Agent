
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
PRICE_FILE = BASE_DIR / "data" / "raw" / "prices" / "all_prices.csv"

print("=" * 65)
print("HENGSENG PRICE DATA QUALITY CHECK")
print("=" * 65)

if not PRICE_FILE.exists():
    raise FileNotFoundError(f"Price file not found: {PRICE_FILE}")

df = pd.read_csv(
    PRICE_FILE,
    dtype={"ticker": str},
    parse_dates=["date"]
)

required_columns = [
    "date", "exchange", "ticker", "company",
    "open", "high", "low", "close", "volume"
]

missing_columns = [
    col for col in required_columns
    if col not in df.columns
]

if missing_columns:
    raise ValueError(f"Missing columns: {missing_columns}")

print(f"\nTotal records: {len(df)}")
print(f"Unique tickers: {df['ticker'].nunique()}")
print(f"Date range: {df['date'].min()} to {df['date'].max()}")

print("\n1. RECORDS PER STOCK")
print("-" * 65)

print(
    df.groupby(["exchange", "ticker", "company"])
      .size()
      .to_string()
)

print("\n2. MISSING VALUES")
print("-" * 65)
print(df[required_columns].isnull().sum().to_string())

print("\n3. DUPLICATE RECORDS")
print("-" * 65)

duplicates = df.duplicated(
    subset=["ticker", "date"]
).sum()

print(f"Duplicate ticker/date rows: {duplicates}")

print("\n4. INVALID PRICE CHECK")
print("-" * 65)

price_columns = ["open", "high", "low", "close"]

for col in price_columns:
    invalid = (df[col] <= 0).sum()
    print(f"{col}: {invalid} zero/negative values")

invalid_ohlc = (
    (df["high"] < df["low"]) |
    (df["high"] < df["open"]) |
    (df["high"] < df["close"]) |
    (df["low"] > df["open"]) |
    (df["low"] > df["close"])
).sum()

print(f"Invalid OHLC relationships: {invalid_ohlc}")

print("\n5. VOLUME CHECK")
print("-" * 65)

print(f"Missing volume: {df['volume'].isna().sum()}")
print(f"Zero volume: {(df['volume'] == 0).sum()}")
print(f"Negative volume: {(df['volume'] < 0).sum()}")

print("\n6. DATE COVERAGE PER STOCK")
print("-" * 65)

for ticker, group in df.groupby("ticker"):
    dates = pd.to_datetime(group["date"]).sort_values()

    print(
        f"{ticker}: "
        f"{dates.min().date()} to {dates.max().date()} | "
        f"{len(dates)} records | "
        f"{dates.nunique()} unique dates"
    )

print("\n7. FINAL CHECK")
print("-" * 65)

checks = {
    "Exactly 10 tickers": df["ticker"].nunique() == 10,
    "No duplicate ticker/date rows": duplicates == 0,
    "No missing required values": df[required_columns].isna().sum().sum() == 0,
    "No non-positive prices": (df[price_columns] <= 0).sum().sum() == 0,
    "Valid OHLC relationships": invalid_ohlc == 0,
}

for name, passed in checks.items():
    print(f"{'PASS' if passed else 'CHECK'}: {name}")

print("\nPrice-data verification completed.")
