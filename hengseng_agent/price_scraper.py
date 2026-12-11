
from pathlib import Path

import pandas as pd
import yfinance as yf


# ==========================================
# CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent
ASSETS_FILE = BASE_DIR / "config" / "assets.csv"
OUTPUT_DIR = BASE_DIR / "data" / "raw" / "prices"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

HISTORY_PERIOD = "2y"
INTERVAL = "1d"


# ==========================================
# LOAD ASSETS
# ==========================================

def load_assets():
    # dtype=str is important: it preserves ticker codes such as 0005.
    df = pd.read_csv(
        ASSETS_FILE,
        dtype=str,
        encoding="utf-8-sig"
    ).fillna("")

    df.columns = [str(col).strip().lower() for col in df.columns]

    required_columns = [
        "exchange",
        "ticker",
        "company",
        "currency",
        "timezone",
        "yfinance_symbol"
    ]

    missing = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing columns in assets.csv: {missing}"
        )

    assets = []

    for _, row in df.iterrows():
        asset = {
            "exchange": row["exchange"].strip(),
            "ticker": row["ticker"].strip(),
            "company": row["company"].strip(),
            "currency": row["currency"].strip(),
            "timezone": row["timezone"].strip(),
            "yfinance_symbol": row["yfinance_symbol"].strip()
        }

        if not asset["yfinance_symbol"]:
            print(
                f"WARNING: No Yahoo Finance symbol for "
                f"{asset['company']}. Skipping."
            )
            continue

        assets.append(asset)

    return assets


# ==========================================
# NORMALIZE YAHOO FINANCE DATA
# ==========================================

def normalize_columns(df):
    """
    yfinance may return ordinary columns or MultiIndex columns.
    Normalize both formats into Open, High, Low, Close, Volume.
    """

    if isinstance(df.columns, pd.MultiIndex):
        normalized = []

        for column in df.columns:
            parts = [str(part) for part in column]

            selected = None

            for part in parts:
                if part.lower() in {
                    "open", "high", "low", "close", "volume"
                }:
                    selected = part
                    break

            normalized.append(selected if selected else parts[0])

        df.columns = normalized

    else:
        df.columns = [
            str(column).strip()
            for column in df.columns
        ]

    return df


# ==========================================
# DOWNLOAD ONE STOCK
# ==========================================

def download_stock(asset):

    symbol = asset["yfinance_symbol"]

    print("\n" + "=" * 55)
    print(f"Company : {asset['company']}")
    print(f"Exchange: {asset['exchange']}")
    print(f"Ticker  : {asset['ticker']}")
    print(f"Yahoo   : {symbol}")
    print("=" * 55)

    try:
        data = yf.download(
            symbol,
            period=HISTORY_PERIOD,
            interval=INTERVAL,
            auto_adjust=True,
            progress=False,
            threads=False
        )

        if data is None or data.empty:
            print(f"FAILED: No price data returned for {symbol}")
            return None

        data = normalize_columns(data)
        data = data.reset_index()

        # Normalize column names.
        data.columns = [
            str(col).strip().lower().replace(" ", "_")
            for col in data.columns
        ]

        # yfinance generally uses Date for daily data.
        if "date" not in data.columns:
            if "datetime" in data.columns:
                data.rename(
                    columns={"datetime": "date"},
                    inplace=True
                )
            else:
                print(f"FAILED: Date column missing for {symbol}")
                return None

        required_price_columns = [
            "open", "high", "low", "close", "volume"
        ]

        missing = [
            col for col in required_price_columns
            if col not in data.columns
        ]

        if missing:
            print(
                f"FAILED: Missing columns for {symbol}: {missing}"
            )
            return None

        # Keep only the fields needed by the prediction pipeline.
        data = data[
            ["date", "open", "high", "low", "close", "volume"]
        ].copy()

        # Attach asset metadata.
        data["exchange"] = asset["exchange"]
        data["ticker"] = asset["ticker"]
        data["company"] = asset["company"]
        data["currency"] = asset["currency"]
        data["timezone"] = asset["timezone"]
        data["yfinance_symbol"] = symbol

        # Convert price and volume fields to numeric values.
        for column in required_price_columns:
            data[column] = pd.to_numeric(
                data[column],
                errors="coerce"
            )

        data.dropna(
            subset=["date", "close"],
            inplace=True
        )

        # Make dates consistent and timezone-independent.
        data["date"] = pd.to_datetime(
            data["date"],
            errors="coerce",
            utc=True
        ).dt.strftime("%Y-%m-%d")

        data.dropna(subset=["date"], inplace=True)

        data = data[
            [
                "date",
                "exchange",
                "ticker",
                "company",
                "currency",
                "timezone",
                "yfinance_symbol",
                "open",
                "high",
                "low",
                "close",
                "volume"
            ]
        ]

        data.sort_values("date", inplace=True)
        data.reset_index(drop=True, inplace=True)

        # Save an individual file for each asset.
        safe_ticker = asset["ticker"]
        individual_file = (
            OUTPUT_DIR / f"{safe_ticker}_prices.csv"
        )

        data.to_csv(individual_file, index=False)

        print(f"SUCCESS: {len(data)} daily records downloaded.")
        print(f"First date: {data['date'].iloc[0]}")
        print(f"Last date : {data['date'].iloc[-1]}")
        print(f"Latest close: {data['close'].iloc[-1]}")
        print(f"Saved: {individual_file}")

        return data

    except Exception as error:
        print(f"ERROR downloading {symbol}: {error}")
        return None


# ==========================================
# MAIN
# ==========================================

def main():

    print("\nHENGSENG PRICE DATA COLLECTION")
    print("=" * 55)

    assets = load_assets()

    print(f"Assets loaded: {len(assets)}")

    all_data = []
    successful = 0
    failed = 0

    for asset in assets:

        result = download_stock(asset)

        if result is not None and not result.empty:
            all_data.append(result)
            successful += 1
        else:
            failed += 1

    print("\n" + "=" * 55)
    print("COLLECTION SUMMARY")
    print("=" * 55)

    print(f"Successful assets: {successful}")
    print(f"Failed assets    : {failed}")

    if not all_data:
        print("\nNo price data was collected.")
        print("Check your internet connection and Yahoo Finance availability.")
        return

    combined = pd.concat(
        all_data,
        ignore_index=True
    )

    combined.sort_values(
        ["exchange", "ticker", "date"],
        inplace=True
    )

    combined.reset_index(drop=True, inplace=True)

    output_file = OUTPUT_DIR / "all_prices.csv"

    combined.to_csv(
        output_file,
        index=False
    )

    print(f"\nTotal price records: {len(combined)}")
    print(f"Combined file saved: {output_file}")

    print("\nRECORDS PER ASSET:")

    summary = (
        combined.groupby(
            ["exchange", "ticker", "company"]
        )
        .size()
        .reset_index(name="records")
    )

    print(summary.to_string(index=False))

    print("\nLATEST PRICE RECORDS:")

    latest = (
        combined.sort_values("date")
        .groupby("ticker")
        .tail(1)
    )

    print(
        latest[
            ["exchange", "ticker", "company", "date", "close", "currency"]
        ].to_string(index=False)
    )

    print("\nPRICE COLLECTION FINISHED.")


if __name__ == "__main__":
    main()
