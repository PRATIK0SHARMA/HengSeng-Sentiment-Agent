
from transformers import pipeline
import torch

MODEL_NAME = "Horizon-Labs/multilingual-sentiment-small"

print("=" * 60)
print("MULTILINGUAL SENTIMENT MODEL TEST")
print("=" * 60)

print("Loading model... First download may take some time.")

classifier = pipeline(
    "text-classification",
    model=MODEL_NAME,
    device="cpu"
)

samples = [
    ("English", "The company's earnings are strong and the stock may rise."),
    ("English", "The company reported disappointing results and investors are worried."),
    ("Chinese", "公司业绩表现强劲，股价可能会上涨。"),
    ("Chinese", "公司业绩令人失望，投资者担心股价下跌。"),
    ("Korean", "회사의 실적이 좋고 주가가 상승할 가능성이 있습니다."),
    ("Korean", "실적이 부진하고 주가 하락이 우려됩니다.")
]

print("\nSENTIMENT RESULTS\n")

for language, sentence in samples:
    result = classifier(sentence)[0]

    print(f"Language:   {language}")
    print(f"Text:       {sentence}")
    print(f"Sentiment:  {result['label']}")
    print(f"Confidence: {result['score']:.4f}")
    print("-" * 60)

print("\nMODEL TEST COMPLETED")
print("PyTorch:", torch.__version__)
