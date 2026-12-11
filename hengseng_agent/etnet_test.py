
import requests
from bs4 import BeautifulSoup

STOCKS = {
    "00700": "Tencent",
    "09988": "Alibaba",
    "00005": "HSBC",
    "01299": "AIA",
    "03690": "Meituan",
}

BASE_URL = (
    "https://funds.etnet.com.hk/www/eng/"
    "stocks/realtime/quote_news.php?code="
)

HEADERS = {
    "User-Agent": "Mozilla/5.0"
}

def main():
    print("========== ET NET ACCESS TEST ==========")

    for code, name in STOCKS.items():
        url = BASE_URL + code

        try:
            response = requests.get(
                url,
                headers=HEADERS,
                timeout=30
            )

            soup = BeautifulSoup(response.text, "html.parser")

            for tag in soup(["script", "style"]):
                tag.decompose()

            text = soup.get_text(" ", strip=True)

            print(f"\n{name} ({code})")
            print("HTTP status:", response.status_code)
            print("Page length:", len(response.text))
            print("Ticker found:", code in text)
            print("Page title:", soup.title.get_text(strip=True)
                  if soup.title else "Not found")
            print("Text preview:", text[:500])

        except Exception as e:
            print(f"\n{name} ({code}) FAILED: {e}")

    print("\n========== TEST COMPLETED ==========")

if __name__ == "__main__":
    main()
