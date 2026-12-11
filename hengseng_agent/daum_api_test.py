
import requests
import json

url = "https://board2.finance.daum.net/gaia/do/stock/read"

params = {
    "articleId": "13580369",
    "bbsId": "stock",
    "pageIndex": "1",
    "viewObj": "1:2:0"
}

headers = {
    "User-Agent": "Mozilla/5.0",
    "Referer": "https://finance.daum.net/",
    "Origin": "https://finance.daum.net"
}

try:
    response = requests.get(
        url,
        params=params,
        headers=headers,
        timeout=20
    )

    print("Status code:", response.status_code)
    print("Final URL:", response.url)
    print("Content type:", response.headers.get("Content-Type"))
    print("Response length:", len(response.text))

    print("\n========== RESPONSE PREVIEW ==========")

    try:
        data = response.json()
        print(json.dumps(data, ensure_ascii=False, indent=2)[:5000])
    except ValueError:
        print(response.text[:5000])

except requests.RequestException as error:
    print("Request failed:", error)
