
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import re

BASE_URL = "https://board2.finance.daum.net/gaia/do/stock/list"

STOCKS = {
    "005930": "Samsung Electronics",
    "000660": "SK Hynix",
    "035420": "NAVER",
    "005380": "Hyundai Motor",
    "035720": "Kakao"
}

session = requests.Session()

session.headers.update({
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://finance.daum.net/"
})

for ticker, name in STOCKS.items():

    print("\n" + "=" * 55)
    print(name, ticker)
    print("=" * 55)

    params = {
        "bbsId": "stock",
        "viewObj": "1:2:0",
        "pageIndex": 1,
        "objCate2": f"2-{ticker}",
        "forceTalkro": "T"
    }

    try:
        response = session.get(
            BASE_URL,
            params=params,
            timeout=30
        )

        print("Status:", response.status_code)
        print("Final URL:", response.url)

        soup = BeautifulSoup(
            response.text,
            "html.parser"
        )

        links = soup.find_all("a", href=True)

        posts = []

        for link in links:

            href = link["href"]

            if "read?" not in href:
                continue

            match = re.search(
                r"articleId=(\d+)",
                href
            )

            if not match:
                continue

            posts.append({
                "id": match.group(1),
                "title": link.get_text(" ", strip=True),
                "url": urljoin(response.url, href)
            })

        print("Post links:", len(posts))

        for post in posts[:8]:
            print("\nID:", post["id"])
            print("Title:", post["title"][:150])

    except requests.RequestException as error:
        print("ERROR:", error)
