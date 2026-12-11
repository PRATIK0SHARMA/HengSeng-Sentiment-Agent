
import json
from pathlib import Path

# Location of our downloaded Naver dataset
DATA_FILE = Path(
    "data/raw/social/dataset_naver-stock-discussion-scraper_2026-12-07_08-39-43-429.json"
)

def main():

    print("========== SOCIAL DATA INSPECTION ==========")

    # Check whether the file exists
    if not DATA_FILE.exists():
        print("ERROR: JSON file not found!")
        return

    # Read JSON data
    with open(DATA_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    print("File loaded successfully!")

    # Check the structure
    print("\nData type:", type(data).__name__)

    if isinstance(data, list):
        print("Total records:", len(data))

        if data:
            print("\nAvailable fields:")
            print(list(data[0].keys()))

            print("\nFirst record:")
            print(json.dumps(data[0], indent=4, ensure_ascii=False))

    elif isinstance(data, dict):
        print("Available top-level keys:", list(data.keys()))
        print("\nData preview:")
        print(json.dumps(data, indent=4, ensure_ascii=False)[:3000])

    else:
        print("Unexpected JSON structure.")

    print("\n========== INSPECTION COMPLETE ==========")


if __name__ == "__main__":
    main()
