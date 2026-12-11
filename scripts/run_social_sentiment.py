
import json
from pathlib import Path
from transformers import pipeline
from tqdm import tqdm

INPUT_FILE = Path("data/processed/social_combined.json")
OUTPUT_FILE = Path("data/processed/social_sentiment_results.json")

MODEL_NAME = "Horizon-Labs/multilingual-sentiment-small"

# Predictions below this confidence are flagged for review.
CONFIDENCE_THRESHOLD = 0.60

print("=" * 65)
print("HENGSENG SOCIAL SENTIMENT ANALYSIS")
print("=" * 65)

# Load standardized dataset.
with open(INPUT_FILE, "r", encoding="utf-8") as f:
    records = json.load(f)

print("Records loaded:", len(records))

# Load the previously downloaded model.
print("\nLoading sentiment model...")

classifier = pipeline(
    "text-classification",
    model=MODEL_NAME,
    device=-1
)

print("Model loaded successfully.")

# Prepare text for classification.
texts = [
    str(record.get("text_for_sentiment") or "")
    if str(record.get("text_for_sentiment") or "").strip()
    else " "
    for record in records
]

print("\nClassifying records...")

results = []

for start in tqdm(range(0, len(texts), 8)):
    batch = texts[start:start + 8]

    batch_results = classifier(
        batch,
        truncation=True,
        max_length=512
    )

    results.extend(batch_results)

# Add model predictions without changing original text.
for record, prediction in zip(records, results):
    label = str(prediction["label"]).lower()
    confidence = float(prediction["score"])

    record["sentiment_label"] = label
    record["sentiment_confidence"] = round(confidence, 4)

    if confidence < CONFIDENCE_THRESHOLD:
        record["sentiment_status"] = "low_confidence"
    else:
        record["sentiment_status"] = "classified"

# Save results.
OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
    json.dump(records, f, ensure_ascii=False, indent=2)

# Summary.
print("\n" + "=" * 65)
print("SENTIMENT ANALYSIS SUMMARY")
print("=" * 65)

sentiment_counts = {}
for record in records:
    label = record["sentiment_label"]
    sentiment_counts[label] = sentiment_counts.get(label, 0) + 1

for label, count in sorted(sentiment_counts.items()):
    print(f"{label}: {count}")

low_confidence = sum(
    r["sentiment_status"] == "low_confidence"
    for r in records
)

print("\nTotal records:", len(records))
print("Low-confidence predictions:", low_confidence)
print("High-confidence predictions:", len(records) - low_confidence)

print("\nSOURCE-WISE SENTIMENT:")

sources = sorted(set(r["source"] for r in records))

for source in sources:
    source_records = [r for r in records if r["source"] == source]

    print(f"\n{source} ({len(source_records)} records)")

    for label in ["positive", "neutral", "negative"]:
        count = sum(
            r["sentiment_label"] == label
            for r in source_records
        )
        print(f"  {label}: {count}")

print("\nOUTPUT FILE:", OUTPUT_FILE)
print("Original standardized dataset remains unchanged.")
print("\nSENTIMENT ANALYSIS COMPLETED")
