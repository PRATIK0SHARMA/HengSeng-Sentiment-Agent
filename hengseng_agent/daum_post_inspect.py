
import requests
from bs4 import BeautifulSoup

url = "https://board2.finance.daum.net/gaia/do/stock/read"

params = {
    "articleId": "13579304",
    "bbsId": "stock",
    "pageIndex": 1,
    "viewObj": "1:2:0"
}

headers = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://finance.daum.net/"
}

response = requests.get(
    url, params=params, headers=headers, timeout=30
)

soup = BeautifulSoup(response.text, "html.parser")

print("Status:", response.status_code)

print("\n========== CONTENT ELEMENTS ==========")

for element in soup.find_all(["div", "td", "span", "p"]):
    text = element.get_text(" ", strip=True)

    if len(text) > 80:
        element_id = element.get("id", "")
        classes = " ".join(element.get("class", []))

        print(
            "\nTAG:", element.name,
            "| ID:", element_id,
            "| CLASS:", classes
        )
        print("TEXT:", text[:500])

print("\n========== TABLE ROWS ==========")

for row in soup.find_all("tr")[:8]:
    print(row.get_text(" | ", strip=True))
