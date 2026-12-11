
import requests
from bs4 import BeautifulSoup

URL = (
    "https://funds.etnet.com.hk/www/eng/stocks/realtime/"
    "quote_news_list.php?section=research&code=700"
)

HEADERS = {
    "User-Agent": "Mozilla/5.0"
}


def main():
    print("========== ET NET LIST PAGE INSPECTION ==========")

    response = requests.get(URL, headers=HEADERS, timeout=30)
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    print("HTTP:", response.status_code)
    print("TITLE:", soup.title.get_text(strip=True) if soup.title else "Not found")

    print("\n========== ARTICLE CONTAINERS ==========")

    containers = soup.select(".DivArticleList")

    print("DivArticleList count:", len(containers))

    for i, container in enumerate(containers[:15], start=1):
        print(f"\nARTICLE {i}")
        print("TEXT:", container.get_text(" ", strip=True)[:500])

        for a in container.find_all("a", href=True):
            print("LINK TEXT:", a.get_text(" ", strip=True))
            print("HREF:", a["href"])

    print("\n========== ARTICLE DETAIL LINKS ==========")

    for a in soup.find_all("a", href=True):
        href = a["href"]

        if "quote_news_detail.php" in href:
            print(a.get_text(" ", strip=True)[:150])
            print(href)

    print("\n========== PAGINATION LINKS ==========")

    for a in soup.find_all("a", href=True):
        href = a["href"]

        if "page=" in href:
            print(a.get_text(" ", strip=True), href)

    print("\n========== INSPECTION COMPLETED ==========")


if __name__ == "__main__":
    main()

