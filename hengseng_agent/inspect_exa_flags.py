
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "processed"


def load(name):
    with open(DATA_DIR / name, "r", encoding="utf-8") as file:
        return json.load(file)


def main():

    candidates = load("exa_sentiment_candidates.json")
    review = load("exa_manual_review.json")

    print("=" * 70)
    print("EXA FLAGGED ARTICLE INSPECTION")
    print("=" * 70)

    print("\n1. RELEVANCE-UNCERTAIN CANDIDATES")
    print("-" * 70)

    uncertain = [
        record for record in candidates
        if "company_relevance_uncertain"
        in record.get("quality_issues", [])
    ]

    print("Total:", len(uncertain))

    for record in uncertain:

        print("\nTicker:", record.get("ticker"))
        print("Company:", record.get("company"))
        print("Title:", record.get("title"))
        print("URL:", record.get("url"))

        text = record.get("text", "")
        print("Text:", str(text)[:600].replace("\n", " "))

        print("Issues:", record.get("quality_issues"))
        print("-" * 60)

    print("\n2. MANUAL REVIEW RECORDS")
    print("-" * 70)

    print("Total:", len(review))

    for record in review:

        print("\nTicker:", record.get("ticker"))
        print("Company:", record.get("company"))
        print("Title:", record.get("title"))
        print("URL:", record.get("url"))
        print("Issues:", record.get("quality_issues"))

        text = record.get("text", "")
        print("Text:", str(text)[:500].replace("\n", " "))

        print("-" * 60)

    print("\nINSPECTION FINISHED.")


if __name__ == "__main__":
    main()
