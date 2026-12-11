
import json
import torch
from pathlib import Path
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from tqdm import tqdm

INPUT_PATH = Path("data/processed/exa_sentiment_candidates_clean.json")
OUTPUT_PATH = Path("data/processed/news_sentiment_results.json")

MODEL_NAME = "Horizon-Labs/multilingual-sentiment-small"
MAX_LENGTH = 512

print("=" * 75)
print("EXA NEWS SENTIMENT CLASSIFICATION")
print("=" * 75)

# Load source data
with INPUT_PATH.open("r", encoding="utf-8") as file:
    data = json.load(file)

records = data["records"]
print("Articles loaded:", len(records))

# Load the existing multilingual model
print("\nLoading tokenizer and model...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME)

model.eval()
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model.to(device)

print("Device:", device)

# Model label mapping
id2label = {
    int(key): value.lower()
    for key, value in model.config.id2label.items()
}

print("Model labels:", id2label)

results = []

print("\nClassifying articles...")

for record in tqdm(records):
    title = str(record.get("title") or "").strip()
    article_text = str(record.get("text") or "").strip()

    # Use both headline and article text
    combined_text = f"{title}. {article_text}"

    inputs = tokenizer(
        combined_text,
        return_tensors="pt",
        truncation=True,
        max_length=MAX_LENGTH,
        padding=True
    )

    inputs = {
        key: value.to(device)
        for key, value in inputs.items()
    }

    with torch.no_grad():
        outputs = model(**inputs)
        probabilities = torch.softmax(outputs.logits, dim=-1)[0]

    predicted_id = int(torch.argmax(probabilities).item())
    confidence = float(probabilities[predicted_id].item())

    sentiment = id2label[predicted_id]

    result = {
        **record,
        "sentiment_label": sentiment,
        "sentiment_confidence": round(confidence, 6),
        "sentiment_status": (
            "high_confidence" if confidence >= 0.60
            else "low_confidence"
        ),
        "sentiment_model": MODEL_NAME,
        "max_input_tokens": MAX_LENGTH
    }

    results.append(result)

# Save results
OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

with OUTPUT_PATH.open("w", encoding="utf-8") as file:
    json.dump(results, file, ensure_ascii=False, indent=2)

# Summary
from collections import Counter

sentiment_counts = Counter(
    item["sentiment_label"] for item in results
)

confidence_counts = Counter(
    item["sentiment_status"] for item in results
)

print("\n" + "=" * 75)
print("NEWS SENTIMENT SUMMARY")
print("=" * 75)

print("Total classified:", len(results))

print("\nSentiment distribution:")
for label in ["positive", "neutral", "negative"]:
    print(f"{label.capitalize():10}: {sentiment_counts[label]}")

print("\nConfidence distribution:")
for status, count in confidence_counts.items():
    print(f"{status:18}: {count}")

print("\nSaved to:", OUTPUT_PATH)
print("=" * 75)
