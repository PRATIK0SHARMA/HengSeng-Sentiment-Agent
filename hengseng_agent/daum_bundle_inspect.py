
import requests
import re

js_url = (
    "https://t1.daumcdn.net/media/kraken/finance/"
    "resources/dist/261207184448/pcFramework.merged.js"
)

headers = {
    "User-Agent": "Mozilla/5.0"
}

response = requests.get(js_url, headers=headers, timeout=30)

print("Status:", response.status_code)
print("JavaScript size:", len(response.text))

js = response.text

keywords = [
    "BOARD_HOST",
    "board2.finance.daum.net",
    "gaia/do",
    "articleId",
    "bbsId",
    "pageIndex",
    "stock/list",
    "stock/read"
]

for keyword in keywords:
    print(f"\n========== {keyword} ==========")

    positions = [
        match.start()
        for match in re.finditer(re.escape(keyword), js, re.IGNORECASE)
    ]

    if not positions:
        print("Not found")
        continue

    for position in positions[:5]:
        start = max(0, position - 250)
        end = min(len(js), position + 500)
        print(js[start:end])
        print("-" * 60)
