
import json
from collections import Counter

import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from tqdm import tqdm

INPUT_PATH = "data/processed/news_sentiment_results.json"
OUTPUT_PATH = "data/processed/news_title_comparison.json"
MODEL_NAME = "Horizon-Labs/multilingual-sentiment-small"

with open(INPUT_PATH, "r", encoding="utf-8") as file:
    records = json.load(file)

print("Loading model...")
tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
model = AutoModelForSequenceClassification.from_pretrained(MODEL_NAME)

device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
model.to(device)
model.eval()

id2label = {
    int(key): value.lower()
    for key, value in model.config.id2label.items()
}

results = []

print("\nClassifying headlines only...")

for record in tqdm(records):
    title = str(record.get("title") or "").strip()

    inputs = tokenizer(
        title,
        return_tensors="pt",
        truncation=True,
        max_length=128,
        padding=True
    )

    inputs = {key: value.to(device) for key, value in inputs.items()}

    with torch.no_grad():
        outputs = model(**inputs)
        probabilities = torch.softmax(outputs.logits, dim=-1)[0]

    predicted_id = int(torch.argmax(probabilities).item())

    title_label = id2label[predicted_id]
    title_confidence = float(probabilities[predicted_id].item())

    results.append({
        "ticker": record.get("ticker"),
        "company": record.get("company"),
        "title": title,
        "full_article_sentiment": record.get("sentiment_label"),
        "full_article_confidence": record.get("sentiment_confidence"),
        "headline_sentiment": title_label,
        "headline_confidence": round(title_confidence, 6),
        "labels_agree": (
            title_label == record.get("sentiment_label")
        )
    })

with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
    json.dump(results, file, ensure_ascii=False, indent=2)

full_counts = Counter(
    item["full_article_sentiment"] for item in results
)

headline_counts = Counter(
    item["headline_sentiment"] for item in results
)

agreements = sum(item["labels_agree"] for item in results)

print("\n" + "=" * 75)
print("FULL ARTICLE VS HEADLINE SENTIMENT")
print("=" * 75)

print("\nFull article:")
for label in ["positive", "neutral", "negative"]:
    print(f"{label}: {full_counts[label]}")

print("\nHeadline only:")
for label in ["positive", "neutral", "negative"]:
    print(f"{label}: {headline_counts[label]}")

print("\nMatching predictions:", agreements, "/", len(results))
print("Different predictions:", len(results) - agreements)

print("\n" + "=" * 75)
print("ARTICLES WHERE PREDICTIONS DIFFER")
print("=" * 75)

for item in results:
    if not item["labels_agree"]:
        print("\nTicker:", item["ticker"])
        print("Title:", item["title"])
        print("Full article:", item["full_article_sentiment"],
              item["full_article_confidence"])
        print("Headline:", item["headline_sentiment"],
              item["headline_confidence"])

print("\nSaved to:", OUTPUT_PATH)
print("COMPARISON COMPLETE")
