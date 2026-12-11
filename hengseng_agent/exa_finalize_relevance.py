
import json
from pathlib import Path
from collections import Counter

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED = BASE_DIR / "data" / "processed"

SOURCE_FILE = PROCESSED / "exa_final_sentiment_candidates.json"
AUDIT_FILE = PROCESSED / "exa_relevance_audit.json"
MANUAL_FILE = PROCESSED / "exa_manual_relevance_reviews.json"
DUPLICATE_FILE = PROCESSED / "exa_manual_duplicate_reviews.json"

OUTPUT_FILE = PROCESSED / "exa_relevance_final.json"


def load_json(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        return json.load(f)


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def main():
    original_articles = load_json(SOURCE_FILE)
    audit = load_json(AUDIT_FILE)
    manual_reviews = load_json(MANUAL_FILE)
    duplicate_reviews = load_json(DUPLICATE_FILE)

    audit_records = audit["records"]

    if len(original_articles) != len(audit_records):
        raise ValueError(
            "Record count mismatch: original articles and audit records "
            "must have the same number of records."
        )

    # Index the automated audit records.
    audit_by_index = {}

    for item in audit_records:
        index = item["record_index"]

        if index in audit_by_index:
            raise ValueError(f"Duplicate audit record_index: {index}")

        audit_by_index[index] = item

    manual_by_number = {
        item["record_number"]: item
        for item in manual_reviews
    }

    duplicate_by_index = {}

    for item in duplicate_reviews:
        primary_index = item["record_a_index"]
        duplicate_index = item["record_b_index"]

        if primary_index in duplicate_by_index:
            raise ValueError("Conflicting duplicate review for primary index.")

        if duplicate_index in duplicate_by_index:
            raise ValueError("Conflicting duplicate review for duplicate index.")

        duplicate_by_index[primary_index] = {
            "status": "primary",
            "duplicate_of_record": None,
            "action": "Keep as primary article"
        }

        duplicate_by_index[duplicate_index] = {
            "status": "confirmed_duplicate",
            "duplicate_of_record": primary_index + 1,
            "action": item["action"]
        }

    final_records = []

    for index, original in enumerate(original_articles):

        if index not in audit_by_index:
            raise ValueError(f"Missing audit record for index {index}")

        audit_record = audit_by_index[index]

        # Verify that the audit record belongs to this original article.
        for field in ("ticker", "title", "url"):
            if original.get(field) != audit_record.get(field):
                raise ValueError(
                    f"Data mismatch at index {index}, field '{field}'. "
                    "Stopping to prevent incorrect article matching."
                )

        # Start with the complete original article.
        result = dict(original)

        # Add the audit metadata without replacing original text or dates.
        result.update({
            "record_index": index,
            "record_number": index + 1,
            "assigned_company_found": audit_record.get(
                "assigned_company_found"
            ),
            "matched_companies": audit_record.get("matched_companies", []),
            "matched_in_title": audit_record.get("matched_in_title", []),
            "matched_in_body": audit_record.get("matched_in_body", []),
            "other_company_tickers": audit_record.get(
                "other_company_tickers", []
            ),
            "market_context_terms": audit_record.get(
                "market_context_terms", []
            ),
            "automated_classification": audit_record.get("classification")
        })

        # Apply manual classification decisions.
        number = index + 1

        if number in manual_by_number:
            review = manual_by_number[number]

            result["final_classification"] = review["classification"]
            result["classification_source"] = "manual_review"
            result["manual_review_reason"] = review["reason"]
        else:
            result["final_classification"] = audit_record.get(
                "classification"
            )
            result["classification_source"] = "automated_keyword_screen"
            result["manual_review_reason"] = None

        # Apply duplicate decisions without deleting records.
        duplicate_info = duplicate_by_index.get(index)

        if duplicate_info:
            result["duplicate_status"] = duplicate_info["status"]
            result["duplicate_of_record"] = duplicate_info[
                "duplicate_of_record"
            ]
            result["duplicate_action"] = duplicate_info["action"]
        else:
            result["duplicate_status"] = "not_confirmed_duplicate"
            result["duplicate_of_record"] = None
            result["duplicate_action"] = None

        # Article 79 has a known publisher-date / Reuters-dateline conflict.
        if number == 79:
            result["date_review_status"] = "requires_manual_verification"
            result["date_review_reason"] = (
                "Stockopedia page date conflicts with the Reuters "
                "dateline in the article body."
            )
        else:
            result["date_review_status"] = "not_flagged"
            result["date_review_reason"] = None

        final_records.append(result)

    classification_counts = Counter(
        r["final_classification"] for r in final_records
    )

    duplicate_counts = Counter(
        r["duplicate_status"] for r in final_records
    )

    missing_text = sum(
        not str(r.get("text") or "").strip()
        for r in final_records
    )

    missing_dates = sum(
        not r.get("published_date")
        for r in final_records
    )

    output = {
        "total_records": len(final_records),
        "manual_reviews_applied": len(manual_reviews),
        "duplicate_reviews_applied": len(duplicate_reviews),
        "classification_counts": dict(classification_counts),
        "duplicate_status_counts": dict(duplicate_counts),
        "missing_text_count": missing_text,
        "missing_published_date_count": missing_dates,
        "records": final_records
    }

    save_json(OUTPUT_FILE, output)

    print("=" * 70)
    print("FINAL EXA RELEVANCE DATASET")
    print("=" * 70)

    print("Total records:", len(final_records))
    print("Manual reviews applied:", len(manual_reviews))
    print("Duplicate reviews applied:", len(duplicate_reviews))

    print("\nFINAL CLASSIFICATIONS:")
    for category, count in sorted(classification_counts.items()):
        print(f"{category}: {count}")

    print("\nDUPLICATE STATUS:")
    for category, count in sorted(duplicate_counts.items()):
        print(f"{category}: {count}")

    print("\nCONTENT INTEGRITY:")
    print("Records missing text:", missing_text)
    print("Records missing publication date:", missing_dates)

    print("\nARTICLE #79 DATE REVIEW:")
    article_79 = final_records[78]
    print("Published date:", article_79.get("published_date"))
    print("Review status:", article_79["date_review_status"])

    print("\nSAMPLE ARTICLE #1:")
    article_1 = final_records[0]
    print("Title:", article_1.get("title"))
    print("Text length:", len(article_1.get("text") or ""))
    print("Published:", article_1.get("published_date"))

    print("\nSaved:", OUTPUT_FILE)
    print("FINALIZATION COMPLETE.")


if __name__ == "__main__":
    main()
