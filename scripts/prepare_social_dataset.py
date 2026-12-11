
import json
from pathlib import Path
from datetime import datetime, timezone
import re

BASE = Path("data/raw/social")
OUTPUT_DIR = Path("data/processed")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "social_combined.json"

# Company names and ticker aliases for identifying Telegram posts.
ASSETS = {
    "0700": ["tencent", "騰訊", "腾讯", "00700"],
    "9988": ["alibaba", "阿里巴巴", "09988"],
    "0005": ["hsbc", "滙豐", "汇丰", "00005"],
    "1299": ["aia", "友邦", "01299"],
    "3690": ["meituan", "美團", "美团", "03690"],
    "005930": ["samsung", "삼성전자", "005930"],
    "000660": ["sk hynix", "sk하이닉스", "하이닉스", "000660"],
    "035420": ["naver", "네이버", "035420"],
    "005380": ["hyundai", "현대자동차", "현대차", "005380"],
    "035720": ["kakao", "카카오", "035720"],
}


def load_json(filename):
    path = BASE / filename
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def normalize_date(value):
    if not value:
        return None

    try:
        dt = datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        )

        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)

        return dt.astimezone(timezone.utc).isoformat()
    except (ValueError, TypeError):
        return None


def detect_language(record, fallback="unknown"):
    return record.get("language") or fallback


def detect_telegram_tickers(text):
    found = []

    text_lower = text.lower()

    for ticker, aliases in ASSETS.items():
        for alias in aliases:
            if alias.isascii() and alias.replace(" ", "").isalnum():
                pattern = r"(?<![a-z0-9])" + re.escape(alias.lower()) + r"(?![a-z0-9])"
                matched = re.search(pattern, text_lower)
            else:
                matched = alias.lower() in text_lower

            if matched:
                found.append(ticker)
                break

    return found


records = []


# --------------------------------------------------
# 1. NAVER FINANCE
# --------------------------------------------------

for item in load_json("naver_all_latest.json"):
    title = item.get("title") or ""
    body = item.get("text") or ""

    records.append({
        "record_id": f"NAVER_{item.get('postId')}",
        "source": "Naver Finance",
        "source_type": "retail_opinion",
        "exchange": "KRX",
        "ticker": str(item.get("stockCode") or ""),
        "company": item.get("stockName"),
        "title": title,
        "text": body,
        "text_for_sentiment": (title + "\n" + body).strip(),
        "published_at_utc": normalize_date(
            item.get("published_at_utc") or item.get("writtenAt")
        ),
        "language": detect_language(item, "ko"),
        "author": item.get("author"),
        "likes": item.get("likes"),
        "views": item.get("views"),
        "reposts": None,
        "url": item.get("url"),
    })


# --------------------------------------------------
# 2. DAUM FINANCE
# --------------------------------------------------

for item in load_json("daum_all_latest.json"):
    title = item.get("title") or ""
    body = item.get("body") or ""

    records.append({
        "record_id": f"DAUM_{item.get('article_id')}",
        "source": "Daum Finance",
        "source_type": "retail_opinion",
        "exchange": "KRX",
        "ticker": str(item.get("ticker") or ""),
        "company": item.get("company"),
        "title": title,
        "text": body,
        "text_for_sentiment": (title + "\n" + body).strip(),
        "published_at_utc": normalize_date(item.get("published_at")),
        "language": detect_language(item, "ko"),
        "author": item.get("author"),
        "likes": item.get("recommendations"),
        "views": item.get("views"),
        "reposts": None,
        "url": item.get("url"),
    })


# --------------------------------------------------
# 3. LIHKG
# --------------------------------------------------

for thread in load_json("lihkg_combined_latest.json"):
    stock_list = thread.get("stocks") or []
    tickers = [
        str(stock.get("ticker"))
        for stock in stock_list
        if stock.get("ticker")
    ]

    ticker = tickers[0] if len(tickers) == 1 else None

    title = thread.get("title") or ""
    main_text = thread.get("main_content") or ""

    records.append({
        "record_id": f"LIHKG_{thread.get('thread_id')}_MAIN",
        "source": "LIHKG",
        "source_type": "retail_opinion",
        "exchange": "HKEX",
        "ticker": ticker,
        "company": stock_list[0].get("company") if len(stock_list) == 1 else None,
        "title": title,
        "text": main_text,
        "text_for_sentiment": (title + "\n" + main_text).strip(),
        "published_at_utc": normalize_date(thread.get("created_at")),
        "language": "zh",
        "author": None,
        "likes": None,
        "views": None,
        "reposts": None,
        "url": thread.get("thread_url"),
    })

    for index, reply in enumerate(thread.get("replies") or []):
        reply_text = reply.get("text") or ""

        if not reply_text.strip():
            continue

        records.append({
            "record_id": f"LIHKG_{thread.get('thread_id')}_REPLY_{index}",
            "source": "LIHKG",
            "source_type": "retail_opinion",
            "exchange": "HKEX",
            "ticker": ticker,
            "company": stock_list[0].get("company") if len(stock_list) == 1 else None,
            "title": title,
            "text": reply_text,
            "text_for_sentiment": (title + "\n" + reply_text).strip(),
            "published_at_utc": normalize_date(reply.get("created_at")),
            "language": "zh",
            "author": reply.get("author"),
            "likes": reply.get("like_count"),
            "views": None,
            "reposts": None,
            "url": thread.get("thread_url"),
        })


# --------------------------------------------------
# 4. TELEGRAM
# --------------------------------------------------

telegram_items = load_json("telegram_hongkongstocks_test.json")

for item in telegram_items:
    if item.get("type") != "post":
        continue

    body = item.get("text") or ""

    if not body.strip():
        continue

    tickers = detect_telegram_tickers(body)

    # Keep unmatched posts for auditing, but don't assign
    # them to an asset without evidence.
    for ticker in tickers:
        records.append({
            "record_id": f"TELEGRAM_{item.get('messageId')}_{ticker}",
            "source": "Telegram - hongkongstocks",
            "source_type": "analyst_commentary",
            "exchange": "HKEX",
            "ticker": ticker,
            "company": None,
            "title": item.get("channelTitle"),
            "text": body,
            "text_for_sentiment": body,
            "published_at_utc": normalize_date(item.get("publishedAt")),
            "language": "zh",
            "author": item.get("channelTitle"),
            "likes": item.get("reactionsTotal"),
            "views": item.get("views"),
            "reposts": None,
            "url": item.get("url"),
        })


# --------------------------------------------------
# 5. BASIC VALIDATION AND EXPORT
# --------------------------------------------------

# Remove duplicate record IDs.
unique_records = {}
for record in records:
    unique_records[record["record_id"]] = record

records = list(unique_records.values())

# Save standardized dataset.
with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(records, f, ensure_ascii=False, indent=2)

print("\n" + "=" * 65)
print("SOCIAL DATASET PREPARATION COMPLETE")
print("=" * 65)

print("Total standardized records:", len(records))
print("Records with text:", sum(bool(r["text"].strip()) for r in records))
print("Records with dates:", sum(bool(r["published_at_utc"]) for r in records))
print("Records with ticker:", sum(bool(r["ticker"]) for r in records))

print("\nSOURCE COUNTS:")
for source in sorted(set(r["source"] for r in records)):
    count = sum(r["source"] == source for r in records)
    print(f"{source}: {count}")

print("\nTICKER COUNTS:")
for ticker in sorted(set(r["ticker"] for r in records if r["ticker"])):
    count = sum(r["ticker"] == ticker for r in records)
    print(f"{ticker}: {count}")

print("\nOUTPUT:", OUTPUT_FILE)
print("Original raw files were not modified.")
