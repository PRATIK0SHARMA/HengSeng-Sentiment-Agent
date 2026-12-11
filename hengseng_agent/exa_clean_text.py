import json
import re
from pathlib import Path
from collections import Counter

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = BASE_DIR / "data/processed/exa_relevance_final.json"
MANUAL_FILE = BASE_DIR / "data/processed/exa_manual_text_reviews.json"

OUTPUT_DIR = BASE_DIR / "data/processed"
CLEAN_FILE = OUTPUT_DIR / "exa_sentiment_candidates_clean.json"
EXCLUDED_FILE = OUTPUT_DIR / "exa_text_exclusions.json"
AUDIT_FILE = OUTPUT_DIR / "exa_text_cleaning_audit.json"


def load_json(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        return json.load(f)


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def clean_text(text, title):
    """
    Conservative cleaning:
    - Normalize line endings and whitespace.
    - Remove repeated title headings.
    - Remove obvious copyright/footer lines.
    - Preserve article paragraphs and uncertain content.
    """
    if not isinstance(text, str):
        return ""

    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = text.split("\n")

    cleaned_lines = []
    normalized_title = re.sub(r"\s+", " ", (title or "")).strip().lower()

    for line in lines:
        stripped = line.strip()

        if not stripped:
            continue

        normalized_line = re.sub(r"\s+", " ", stripped).strip().lower()

        # Remove exact repeated title lines and Markdown title headings.
        title_candidate = normalized_line.lstrip("#").strip()
        if normalized_title and title_candidate == normalized_title:
            continue

        # Remove obvious copyright-only footer lines.
        if re.search(
            r"^(copyright|©|all rights reserved|版权所有)",
            stripped,
            flags=re.IGNORECASE
        ):
            continue

        cleaned_lines.append(stripped)

    result = "\n".join(cleaned_lines)
    result = re.sub(r"[ \t]+", " ", result)
    result = re.sub(r"\n{3,}", "\n\n", result)

    return result.strip()


def main():
    original = load_json(INPUT_FILE)
    manual_reviews = load_json(MANUAL_FILE)

    records = original["records"]

    review_map = {
        item["record_number"]: item
        for item in manual_reviews
    }

    clean_records = []
    excluded_records = []
    audit_records = []

    for record in records:
        item = dict(record)

        record_number = item.get("record_number")
        original_text = item.get("text") or ""
        title = item.get("title") or ""

        cleaned = clean_text(original_text, title)

        item["original_text_length"] = len(original_text)
        item["cleaned_text"] = cleaned
        item["cleaned_text_length"] = len(cleaned)

        flags = []

        if len(original_text) >= 5000:
            flags.append("possibly_truncated_at_exa_limit")

        if len(original_text) > 4000:
            flags.append("long_text_requires_body_review")

        if len(original_text) < 500:
            flags.append("short_text_manual_reviewed")

        if item.get("date_review_status") == "requires_manual_verification":
            flags.append("publication_date_requires_verification")

        if item.get("duplicate_status") == "confirmed_duplicate":
            flags.append("confirmed_syndicated_duplicate")

        if item.get("final_classification") in ("market_wide", "sector_wide"):
            flags.append("not_company_specific_news")

        review = review_map.get(record_number)

        if review:
            item["manual_text_decision"] = review["decision"]
            item["manual_text_review_reason"] = review["reason"]
        else:
            item["manual_text_decision"] = "not_manually_reviewed"
            item["manual_text_review_reason"] = None

        item["text_quality_flags"] = flags

        exclusion_reason = None

        if review and review["decision"] == "exclude":
            exclusion_reason = "manual_exclusion"

        elif item.get("duplicate_status") == "confirmed_duplicate":
            exclusion_reason = "confirmed_syndicated_duplicate"

        if exclusion_reason:
            item["exclusion_reason"] = exclusion_reason
            excluded_records.append(item)
        else:
            item["exclusion_reason"] = None
            clean_records.append(item)

        audit_records.append({
            "record_number": record_number,
            "ticker": item.get("ticker"),
            "title": title,
            "original_text_length": len(original_text),
            "cleaned_text_length": len(cleaned),
            "manual_decision": item["manual_text_decision"],
            "duplicate_status": item.get("duplicate_status"),
            "exclusion_reason": exclusion_reason,
            "quality_flags": flags
        })

    save_json(CLEAN_FILE, {
        "description": (
            "Conservatively cleaned Exa news candidates. "
            "Original extracted text is preserved in each record."
        ),
        "total_input_records": len(records),
        "total_clean_candidates": len(clean_records),
        "total_excluded_records": len(excluded_records),
        "records": clean_records
    })

    save_json(EXCLUDED_FILE, {
        "description": "Records excluded from independent sentiment candidates.",
        "total_excluded_records": len(excluded_records),
        "records": excluded_records
    })

    save_json(AUDIT_FILE, {
        "total_input_records": len(records),
        "total_clean_candidates": len(clean_records),
        "total_excluded_records": len(excluded_records),
        "manual_reviews_applied": len(review_map),
        "manual_keep": sum(
            x.get("manual_decision") == "keep"
            for x in audit_records
        ),
        "manual_exclude": sum(
            x.get("manual_decision") == "exclude"
            for x in audit_records
        ),
        "quality_flag_counts": dict(
            Counter(
                flag
                for record in audit_records
                for flag in record["quality_flags"]
            )
        ),
        "records": audit_records
    })

    print("=" * 75)
    print("EXA TEXT CLEANING PIPELINE")
    print("=" * 75)

    print("Input records:", len(records))
    print("Manual reviews applied:", len(review_map))
    print("Manual keep:", sum(
        x.get("manual_decision") == "keep"
        for x in audit_records
    ))
    print("Manual exclude:", sum(
        x.get("manual_decision") == "exclude"
        for x in audit_records
    ))
    print("Clean candidates:", len(clean_records))
    print("Excluded records:", len(excluded_records))

    print("\nQUALITY FLAGS:")
    for name, count in Counter(
        flag
        for record in audit_records
        for flag in record["quality_flags"]
    ).items():
        print(f"{name}: {count}")

    print("\nEXCLUSION BREAKDOWN:")
    for name, count in Counter(
        x["exclusion_reason"] for x in excluded_records
    ).items():
        print(f"{name}: {count}")

    print("\nOUTPUT FILES:")
    print(CLEAN_FILE)
    print(EXCLUDED_FILE)
    print(AUDIT_FILE)

    print("\nTEXT CLEANING COMPLETE")


if __name__ == "__main__":
    main()
