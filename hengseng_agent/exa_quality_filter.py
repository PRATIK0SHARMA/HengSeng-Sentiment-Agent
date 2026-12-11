
import json
import re
from pathlib import Path
from collections import defaultdict

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = BASE_DIR / "data" / "raw" / "news" / "exa_all_latest.json"
OUTPUT_DIR = BASE_DIR / "data" / "processed"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

CANDIDATE_FILE = OUTPUT_DIR / "exa_sentiment_candidates.json"
REVIEW_FILE = OUTPUT_DIR / "exa_manual_review.json"
DUPLICATE_FILE = OUTPUT_DIR / "exa_duplicate_articles.json"
REPORT_FILE = OUTPUT_DIR / "exa_quality_report.json"


ALIASES = {
    "0005": [
        "HSBC", "HSBC Holdings", "汇丰", "滙豐"
    ],
    "0700": [
        "Tencent", "Tencent Holdings", "腾讯", "騰訊"
    ],
    "1299": [
        "AIA", "AIA Group", "友邦", "友邦保险", "友邦保險"
    ],
    "3690": [
        "Meituan", "美团", "美團"
    ],
    "9988": [
        "Alibaba", "Alibaba Group", "阿里巴巴"
    ],
    "000660": [
        "SK Hynix", "SK hynix", "SK하이닉스", "에스케이하이닉스"
    ],
    "005380": [
        "Hyundai Motor", "Hyundai", "현대자동차", "현대차"
    ],
    "005930": [
        "Samsung Electronics", "Samsung", "삼성전자"
    ],
    "035420": [
        "NAVER", "Naver Corporation", "네이버"
    ],
    "035720": [
        "Kakao", "Kakao Corporation", "카카오"
    ],
}


def normalize_text(value):
    return re.sub(r"\s+", " ", str(value or "")).lower()


def is_quote_or_profile_page(record):

    url = normalize_text(record.get("url"))
    title = normalize_text(record.get("title"))

    patterns = [
        "/quote/",
        "/quote?",
        "/latest-news/",
        "stock-price-news-quote-history",
        "stock price, news, quote",
    ]

    return any(
        pattern in url or pattern in title
        for pattern in patterns
    )


def has_company_relevance(record):

    ticker = str(record.get("ticker", "")).strip()
    aliases = ALIASES.get(ticker, [])

    content = normalize_text(
        str(record.get("title", "")) + " " +
        str(record.get("text", ""))
    )

    for alias in aliases:

        if normalize_text(alias) in content:
            return True

    # Check exact stock code with optional leading zeroes.
    ticker_number = ticker.lstrip("0")

    if ticker_number:

        pattern = (
            r"(?<!\d)" +
            re.escape(ticker_number) +
            r"(?!\d)"
        )

        if re.search(pattern, content):
            return True

    return False


def main():

    with open(INPUT_FILE, "r", encoding="utf-8") as file:
        records = json.load(file)

    print("=" * 70)
    print("EXA MULTILINGUAL QUALITY FILTER")
    print("=" * 70)

    print("\nOriginal records:", len(records))

    # 1. Global URL duplicate detection.
    url_groups = defaultdict(list)

    for index, record in enumerate(records):

        url = (
            str(record.get("url", ""))
            .strip()
            .lower()
            .rstrip("/")
        )

        if url:
            url_groups[url].append(index)

    duplicate_indexes = set()
    duplicate_records = []

    for url, indexes in url_groups.items():

        if len(indexes) > 1:

            duplicate_indexes.update(indexes)

            for index in indexes:

                item = dict(records[index])
                item["quality_issues"] = [
                    "duplicate_url_across_records"
                ]

                duplicate_records.append(item)

    # 2. Quality classification.
    candidates = []
    review = []

    quote_pages = 0
    relevance_uncertain = 0
    midnight_dates = 0

    for index, original in enumerate(records):

        record = dict(original)
        issues = []

        required = [
            "ticker",
            "company",
            "title",
            "url",
            "published_date",
            "text",
        ]

        missing = [
            field for field in required
            if not str(record.get(field, "")).strip()
        ]

        if missing:
            issues.append(
                "missing_fields:" + ",".join(missing)
            )

        if index in duplicate_indexes:
            issues.append("duplicate_url_across_records")

        if is_quote_or_profile_page(record):

            issues.append("possible_stock_quote_or_profile_page")
            quote_pages += 1

        if not has_company_relevance(record):

            issues.append("company_relevance_uncertain")
            relevance_uncertain += 1

        published = str(record.get("published_date", ""))

        if re.search(
            r"T00:00:00(?:\.000)?(?:Z|\+00:00)?$",
            published
        ):

            issues.append("metadata_time_is_midnight_utc")
            midnight_dates += 1

        record["quality_issues"] = issues

        blocking = (
            missing
            or index in duplicate_indexes
            or is_quote_or_profile_page(record)
        )

        if blocking:
            review.append(record)
        else:
            candidates.append(record)

    # 3. Save datasets.
    for path, data in [
        (CANDIDATE_FILE, candidates),
        (REVIEW_FILE, review),
        (DUPLICATE_FILE, duplicate_records),
    ]:

        with open(path, "w", encoding="utf-8") as file:
            json.dump(data, file, ensure_ascii=False, indent=2)

    # 4. Report.
    candidate_counts = defaultdict(int)
    review_counts = defaultdict(int)

    for record in candidates:
        candidate_counts[record["ticker"]] += 1

    for record in review:
        review_counts[record["ticker"]] += 1

    report = {
        "input_records": len(records),
        "candidate_records": len(candidates),
        "manual_review_records": len(review),
        "duplicate_records": len(duplicate_records),
        "quote_profile_pages": quote_pages,
        "relevance_uncertain_records": relevance_uncertain,
        "midnight_metadata_dates": midnight_dates,
        "candidate_counts_by_ticker": dict(candidate_counts),
        "review_counts_by_ticker": dict(review_counts),
    }

    with open(REPORT_FILE, "w", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=2)

    print("\nFILTER RESULTS")
    print("-" * 70)

    for key, value in report.items():

        if isinstance(value, dict):
            continue

        print(f"{key}: {value}")

    print("\nCANDIDATES BY TICKER")
    for ticker, count in sorted(candidate_counts.items()):
        print(ticker, ":", count)

    print("\nMANUAL REVIEW BY TICKER")
    for ticker, count in sorted(review_counts.items()):
        print(ticker, ":", count)

    print("\nFiles saved successfully.")
    print("EXA MULTILINGUAL FILTER FINISHED.")


if __name__ == "__main__":
    main()
