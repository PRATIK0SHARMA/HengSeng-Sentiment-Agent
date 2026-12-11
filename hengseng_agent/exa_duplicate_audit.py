
import json
import re
from pathlib import Path
from itertools import combinations
from difflib import SequenceMatcher
from urllib.parse import urlparse

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    BASE_DIR / "data" / "processed"
    / "exa_final_sentiment_candidates.json"
)

OUTPUT_FILE = (
    BASE_DIR / "data" / "processed"
    / "exa_duplicate_audit_v2.json"
)

GENERIC_TITLES = {
    "aastocks financial news",
    "financial news",
    "stock market news",
}


def normalize(text):
    text = (text or "").lower()

    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"[^a-z0-9\uac00-\ud7a3\u4e00-\u9fff]+", " ", text)

    return " ".join(text.split())


def get_domain(url):
    return urlparse(url or "").netloc.lower().replace("www.", "")


def get_article_body(text):
    text = text or ""

    # Remove common page headings and formatting.
    text = re.sub(r"(?im)^#+\s*", "", text)
    text = re.sub(
        r"(?i)this article first appeared on [^.]+\.",
        " ",
        text
    )

    # Remove UCapital-style AI-generated appended market summaries.
    text = re.split(
        r"(?i)market impact|impact of the latest news on the assets",
        text
    )[0]

    return normalize(text)


def similarity(a, b):
    if not a or not b:
        return 0.0

    return SequenceMatcher(None, a, b).ratio()


def extract_wire_attribution(text):
    text = text or ""

    patterns = [
        r"this article first appeared on ([^.\n]+)",
        r"from the wire\s*[·:]\s*([^\n]+)",
        r"source\s*:\s*([^\n]+)",
    ]

    for pattern in patterns:
        match = re.search(pattern, text, re.I)

        if match:
            return normalize(match.group(1))

    return ""


def main():
    records = json.load(open(INPUT_FILE, encoding="utf-8"))

    possible_pairs = []

    for (i, a), (j, b) in combinations(enumerate(records), 2):

        url_a = (a.get("url") or "").strip().rstrip("/").lower()
        url_b = (b.get("url") or "").strip().rstrip("/").lower()

        title_a = normalize(a.get("title"))
        title_b = normalize(b.get("title"))

        body_a = get_article_body(a.get("text"))
        body_b = get_article_body(b.get("text"))

        title_score = similarity(title_a, title_b)
        body_score = similarity(body_a[:2500], body_b[:2500])

        same_url = bool(url_a and url_a == url_b)

        generic_title = (
            title_a in GENERIC_TITLES
            or title_b in GENERIC_TITLES
        )

        wire_a = extract_wire_attribution(a.get("text"))
        wire_b = extract_wire_attribution(b.get("text"))

        same_wire = bool(wire_a and wire_a == wire_b)

        reasons = []

        if same_url:
            reasons.append("exact_url_match")

        if body_score >= 0.75:
            reasons.append("high_article_text_similarity")

        if same_wire and body_score >= 0.35:
            reasons.append("same_wire_attribution")

        if (
            title_score >= 0.75
            and not generic_title
            and body_score >= 0.30
        ):
            reasons.append("similar_title_and_text")

        # Do not flag pairs based only on generic titles.
        if reasons:
            possible_pairs.append({
                "record_a_index": i,
                "record_b_index": j,
                "ticker_a": a.get("ticker"),
                "ticker_b": b.get("ticker"),
                "title_a": a.get("title"),
                "title_b": b.get("title"),
                "url_a": a.get("url"),
                "url_b": b.get("url"),
                "title_similarity": round(title_score, 3),
                "text_similarity": round(body_score, 3),
                "same_wire_attribution": same_wire,
                "wire_a": wire_a,
                "wire_b": wire_b,
                "reasons": reasons,
                "classification": "requires_manual_confirmation",
            })

    possible_pairs.sort(
        key=lambda x: (
            x["text_similarity"],
            x["title_similarity"]
        ),
        reverse=True
    )

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        json.dump(
            possible_pairs,
            f,
            ensure_ascii=False,
            indent=2
        )

    print("=" * 70)
    print("IMPROVED EXA DUPLICATE AUDIT")
    print("=" * 70)

    print("Total articles:", len(records))
    print("Possible duplicate pairs:", len(possible_pairs))

    for item in possible_pairs:
        print("\nRecords:",
              item["record_a_index"] + 1,
              "and",
              item["record_b_index"] + 1)

        print("Tickers:", item["ticker_a"], "/", item["ticker_b"])
        print("Title A:", item["title_a"])
        print("Title B:", item["title_b"])
        print("Text similarity:", item["text_similarity"])
        print("Wire attribution:", item["same_wire_attribution"])
        print("Reasons:", ", ".join(item["reasons"]))

    print("\nSaved:", OUTPUT_FILE.name)
    print("AUDIT COMPLETE.")


if __name__ == "__main__":
    main()
