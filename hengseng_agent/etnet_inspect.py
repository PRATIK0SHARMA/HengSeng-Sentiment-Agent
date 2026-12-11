
import requests
from bs4 import BeautifulSoup
from pathlib import Path
import re

URL = "https://funds.etnet.com.hk/www/eng/stocks/realtime/quote_news.php?code=00700"

HEADERS = {
    "User-Agent": "Mozilla/5.0"
}

OUTPUT_DIR = Path("data/raw/news")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def main():
    print("========== ET NET HTML INSPECTION ==========")

    response = requests.get(URL, headers=HEADERS, timeout=30)
    response.raise_for_status()

    html = response.text

    # Save original HTML for detailed inspection
    output_file = OUTPUT_DIR / "etnet_tencent_inspection.html"
    output_file.write_text(html, encoding="utf-8")

    soup = BeautifulSoup(html, "html.parser")

    print("\nPAGE TITLE:")
    print(soup.title.get_text(strip=True) if soup.title else "Not found")

    print("\n========== RELEVANT LINKS ==========")

    count = 0

    for a in soup.find_all("a", href=True):
        title = a.get_text(" ", strip=True)
        href = a["href"]

        if not title:
            continue

        combined = (title + " " + href).lower()

        if any(word in combined for word in [
            "news", "research", "report", "article",
            "comment", "2026", "2025"
        ]):
            print(f"\nTitle: {title[:200]}")
            print(f"URL: {href}")
            count += 1

            if count >= 50:
                break

    print("\nRelevant links found:", count)

    print("\n========== TABLE INSPECTION ==========")

    for index, table in enumerate(soup.find_all("table")[:10], start=1):
        rows = table.find_all("tr")

        print(f"\nTable {index}: {len(rows)} rows")

        for row in rows[:5]:
            print(row.get_text(" | ", strip=True)[:500])

    print("\n========== DATE PATTERNS ==========")

    dates = re.findall(
        r"\b(?:2025|2026)[/-]\d{1,2}[/-]\d{1,2}"
        r"(?:\s+\d{1,2}:\d{2})?\b",
        soup.get_text(" ", strip=True)
    )

    for date in dates[:30]:
        print(date)

    print("\nOriginal HTML saved to:", output_file)
    print("\n========== INSPECTION COMPLETED ==========")


if __name__ == "__main__":
    main()
