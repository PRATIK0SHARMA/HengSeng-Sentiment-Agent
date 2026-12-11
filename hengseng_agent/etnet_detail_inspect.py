
import requests
from bs4 import BeautifulSoup
from pathlib import Path

URL = (
    "https://funds.etnet.com.hk/www/eng/stocks/realtime/"
    "quote_news_detail.php?section=research"
    "&newsid=20261206731&page=1&code=700"
)

HEADERS = {
    "User-Agent": "Mozilla/5.0"
}

OUTPUT_DIR = Path("data/raw/news")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def main():
    print("========== ET NET ARTICLE DETAIL ==========")

    response = requests.get(URL, headers=HEADERS, timeout=30)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    # Save complete HTML
    output_file = OUTPUT_DIR / "etnet_article_inspection.html"
    output_file.write_text(response.text, encoding="utf-8")

    print("\nHTTP STATUS:", response.status_code)
    print("PAGE TITLE:", soup.title.get_text(strip=True) if soup.title else "Not found")

    print("\n========== META INFORMATION ==========")

    for meta in soup.find_all("meta"):
        key = meta.get("property") or meta.get("name")
        value = meta.get("content")

        if key and value:
            print(f"{key}: {value}")

    print("\n========== HEADINGS ==========")

    for heading in soup.find_all(["h1", "h2", "h3"]):
        text = heading.get_text(" ", strip=True)
        if text:
            print(text)

    print("\n========== ARTICLE TEXT CANDIDATES ==========")

    for tag in soup.find_all(["article", "div", "section"]):
        text = tag.get_text(" ", strip=True)

        # Print substantial content containers, avoiding huge page wrappers
        if 200 <= len(text) <= 5000:
            print("\nTAG:", tag.name)
            print("CLASS:", tag.get("class"))
            print("ID:", tag.get("id"))
            print("TEXT:", text[:1500])

    print("\n========== COMPLETE PAGE TEXT ==========")

    for line in soup.stripped_strings:
        if len(line) > 15:
            print(line[:500])

    print("\nHTML saved to:", output_file)
    print("\n========== INSPECTION COMPLETE ==========")


if __name__ == "__main__":
    main()
