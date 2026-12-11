
import json
import re
from pathlib import Path
from collections import Counter

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    BASE_DIR / "data" / "processed"
    / "exa_final_sentiment_candidates.json"
)

OUTPUT_FILE = (
    BASE_DIR / "data" / "processed"
    / "exa_relevance_audit.json"
)

# Company aliases used to identify which companies an article discusses.
ALIASES = {
    "0005": [
        "HSBC Holdings", "HSBC", "汇丰", "滙豐"
    ],
    "0700": [
        "Tencent Holdings", "Tencent", "腾讯", "騰訊"
    ],
    "1299": [
        "AIA Group", "AIA", "友邦保险", "友邦保險", "友邦"
    ],
    "3690": [
        "Meituan", "美团", "美團"
    ],
    "9988": [
        "Alibaba Group", "Alibaba", "阿里巴巴"
    ],
    "000660": [
        "SK Hynix", "SK하이닉스", "에스케이하이닉스"
    ],
    "005380": [
        "Hyundai Motor", "Hyundai", "현대자동차", "현대차"
    ],
    "005930": [
        "Samsung Electronics", "Samsung", "삼성전자"
    ],
    "035420": [
        "NAVER Corporation", "NAVER", "네이버"
    ],
    "035720": [
        "Kakao Corporation", "Kakao", "카카오"
    ],
}

MARKET_TERMS = [
    "hang seng index",
    "hang seng",
    "hong kong stock market",
    "hong kong shares",
    "korean stock market",
    "kospi",
    "kosdaq",
    "stock market",
    "equity market",
    "market-wide",
    "market rebound",
    "market selloff",
    "market rally",
    "market decline",
    "technology sector",
    "tech stocks",
    "중국 증시",
    "홍콩 증시",
    "한국 증시",
    "코스피",
    "코스닥",
    "항셍지수",
    "恒生指数",
    "恒生指數",
    "港股",
    "韓股",
    "股市",
]


def normalize(text):
    return (text or "").lower()


def alias_found(alias, text):
    alias_lower = alias.lower()

    # Use word boundaries for English/numeric aliases.
    if re.search(r"[a-z0-9]", alias_lower):
        pattern = (
            r"(?<![a-z0-9])"
            + re.escape(alias_lower)
            + r"(?![a-z0-9])"
        )
        return re.search(pattern, text) is not None

    # Chinese and Korean aliases do not use spaces consistently.
    return alias_lower in text


def find_companies(text):
    found = {}

    for ticker, aliases in ALIASES.items():
        matched = [
            alias for alias in aliases
            if alias_found(alias, text)
        ]

        if matched:
            found[ticker] = matched

    return found


def find_market_terms(text):
    return [
        term for term in MARKET_TERMS
        if term.lower() in text
    ]


def audit_article(article, index):
    title = normalize(article.get("title"))
    body = normalize(article.get("text"))

    combined_text = title + "\n" + body

    title_companies = find_companies(title)
    body_companies = find_companies(body)
    all_companies = find_companies(combined_text)

    assigned_ticker = str(article.get("ticker", "")).zfill(4)

    assigned_found = assigned_ticker in all_companies

    other_tickers = [
        ticker for ticker in all_companies
        if ticker != assigned_ticker
    ]

    market_terms = find_market_terms(combined_text)

    # Classification is a keyword-based screening result,
    # not a final semantic judgement.
    if assigned_found and other_tickers:
        classification = "multi_company"

    elif assigned_found:
        classification = "company_specific"

    elif other_tickers:
        classification = "potentially_mismatched"

    elif market_terms:
        classification = "market_wide"

    else:
        classification = "needs_manual_review"

    return {
        "record_index": index,
        "record_number": index + 1,
        "ticker": article.get("ticker"),
        "company": article.get("company"),
        "title": article.get("title"),
        "url": article.get("url"),
        "assigned_company_found": assigned_found,
        "matched_companies": all_companies,
        "matched_in_title": title_companies,
        "matched_in_body": body_companies,
        "other_company_tickers": other_tickers,
        "market_context_terms": market_terms,
        "classification": classification,
    }


def main():
    with open(INPUT_FILE, encoding="utf-8-sig") as f:
        articles = json.load(f)

    results = [
        audit_article(article, index)
        for index, article in enumerate(articles)
    ]

    counts = Counter(
        item["classification"] for item in results
    )

    output = {
        "total_articles": len(articles),
        "classification_counts": dict(counts),
        "method": (
            "Keyword-based screening using company aliases "
            "and market-context terms. Manual review is required "
            "before treating classifications as final."
        ),
        "records": results,
    }

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print("=" * 70)
    print("EXA TICKER RELEVANCE AUDIT")
    print("=" * 70)

    print("Total articles:", len(articles))

    print("\nCLASSIFICATION COUNTS:")
    for category in [
        "company_specific",
        "multi_company",
        "market_wide",
        "potentially_mismatched",
        "needs_manual_review",
    ]:
        print(f"{category}: {counts.get(category, 0)}")

    print("\nARTICLE-BY-ARTICLE RESULTS:")

    for item in results:
        matched = ", ".join(item["matched_companies"].keys())
        if not matched:
            matched = "None detected"

        print(
            f"\n#{item['record_number']} | "
            f"{item['ticker']} | "
            f"{item['classification']}"
        )
        print("Title:", item["title"])
        print("Matched companies:", matched)
        print(
            "Assigned company found:",
            item["assigned_company_found"]
        )

    print("\nSaved:", OUTPUT_FILE)
    print("RELEVANCE AUDIT COMPLETE.")


if __name__ == "__main__":
    main()
