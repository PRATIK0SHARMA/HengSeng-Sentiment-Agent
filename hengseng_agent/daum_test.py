
import requests
from bs4 import BeautifulSoup

urls = {
    "discussion_list": "https://finance.daum.net/domestic/stocks/005930/talks",
    "sample_post": "https://finance.daum.net/domestic/stocks/005930/talks/13580369"
}

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Referer": "https://finance.daum.net/"
}

for name, url in urls.items():
    print(f"\n========== {name.upper()} ==========")

    try:
        response = requests.get(
            url,
            headers=headers,
            timeout=20
        )

        print("Status code:", response.status_code)
        print("Final URL:", response.url)
        print("HTML length:", len(response.text))

        if response.status_code == 200:
            soup = BeautifulSoup(response.text, "html.parser")

            print("Page title:", soup.title.get_text(strip=True) if soup.title else "No title")
            print("\nPage text preview:")
            print(soup.get_text(" ", strip=True)[:1500])

            with open(f"data/raw/social/daum_{name}.html", "w", encoding="utf-8") as file:
                file.write(response.text)

            print("\nHTML saved successfully.")

        else:
            print("Page could not be retrieved directly.")

    except Exception as error:
        print("Error:", error)
