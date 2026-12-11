
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

url = "https://board2.finance.daum.net/gaia/do/stock/list"

params = {
    "bbsId": "stock",
    "viewObj": "1:2:0",
    "pageIndex": 1,
    "objCate2": "2-005930",
    "forceTalkro": "T"
}

headers = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://finance.daum.net/domestic/stocks/005930/talks"
}

response = requests.get(
    url,
    params=params,
    headers=headers,
    timeout=30
)

print("Status:", response.status_code)
print("Final URL:", response.url)
print("HTML length:", len(response.text))

if response.status_code == 200:
    soup = BeautifulSoup(response.text, "html.parser")

    print("\n========== PAGE TEXT ==========")
    print(soup.get_text(" ", strip=True)[:5000])

    print("\n========== POST LINKS ==========")

    count = 0

    for link in soup.find_all("a", href=True):
        href = link["href"]

        if "read" in href or "articleId" in href:
            print(
                "Title:", link.get_text(" ", strip=True),
                "| URL:", urljoin(response.url, href)
            )
            count += 1

    print("\nPossible post links:", count)

    with open(
        "data/raw/social/daum_samsung_list.html",
        "w",
        encoding="utf-8"
    ) as file:
        file.write(response.text)

    print("HTML saved successfully.")

else:
    print(response.text[:1000])
