
import requests
import json
import re
import time

from pathlib import Path
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse, parse_qs


# =====================================================
# CONFIGURATION
# =====================================================

BASE_URL = "https://board2.finance.daum.net/gaia/do/stock"

OUTPUT_DIR = Path("data/raw/social")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

STOCKS = {
    "005930": "Samsung Electronics",
    "000660": "SK Hynix",
    "035420": "NAVER",
    "005380": "Hyundai Motor",
    "035720": "Kakao"
}

MAX_PAGES = 5
MAX_POSTS_PER_STOCK = 100
DAYS_BACK = 10

KOREA_TZ = ZoneInfo("Asia/Seoul")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Referer": "https://finance.daum.net/",
    "Origin": "https://finance.daum.net"
}

session = requests.Session()
session.headers.update(HEADERS)


# =====================================================
# DATE HELPERS
# =====================================================

def get_cutoff():
    return datetime.now(timezone.utc) - timedelta(days=DAYS_BACK)


def parse_post_date(text):

    patterns = [
        r"(\d{4}\.\d{2}\.\d{2}\s+\d{2}:\d{2})",
        r"(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2})"
    ]

    for pattern in patterns:

        match = re.search(pattern, text)

        if not match:
            continue

        value = match.group(1)

        for date_format in (
            "%Y.%m.%d %H:%M",
            "%Y-%m-%d %H:%M"
        ):
            try:
                parsed = datetime.strptime(
                    value,
                    date_format
                )

                return parsed.replace(
                    tzinfo=KOREA_TZ
                ).astimezone(timezone.utc).isoformat()

            except ValueError:
                continue

    return None


# =====================================================
# POST ID EXTRACTION
# =====================================================

def extract_article_id(href):

    parsed = urlparse(href)
    params = parse_qs(parsed.query)

    article_ids = params.get("articleId")

    if article_ids:
        return article_ids[0]

    match = re.search(
        r"articleId=(\d+)",
        href
    )

    return match.group(1) if match else None


# =====================================================
# COLLECT DISCUSSION LIST
# =====================================================

def collect_list(ticker, stock_name):

    posts = []
    seen_ids = set()

    for page in range(1, MAX_PAGES + 1):

        url = f"{BASE_URL}/list"

        params = {
            "bbsId": "stock",
            "viewObj": "1:2:0",
            "pageIndex": page,
            "objCate2": f"2-{ticker}",
            "forceTalkro": "T"
        }

        try:

            response = session.get(
                url,
                params=params,
                timeout=30
            )

            response.raise_for_status()

            soup = BeautifulSoup(
                response.text,
                "html.parser"
            )

            links = soup.find_all(
                "a",
                href=True
            )

            page_count = 0

            for link in links:

                href = link["href"]

                if (
                    "read?" not in href
                    and "/read?" not in href
                ):
                    continue

                article_id = extract_article_id(href)

                if not article_id:
                    continue

                if article_id in seen_ids:
                    continue

                title = link.get_text(
                    " ",
                    strip=True
                )

                if not title:
                    continue

                seen_ids.add(article_id)

                post_url = urljoin(
                    response.url,
                    href
                )

                posts.append({
                    "article_id": article_id,
                    "ticker": ticker,
                    "company": stock_name,
                    "title": title,
                    "url": post_url
                })

                page_count += 1

            print(
                f"  Page {page}: {page_count} posts discovered"
            )

            if page_count == 0:
                break

        except requests.RequestException as error:

            print(
                f"  List error for {ticker}: {error}"
            )

            break

        time.sleep(0.2)

    print(
        f"  Discovered {len(posts)} unique posts"
    )

    return posts[:MAX_POSTS_PER_STOCK]


# =====================================================
# EXTRACT INDIVIDUAL POST
# =====================================================

def collect_post(post):

    try:

        response = session.get(
            post["url"],
            timeout=30
        )

        response.raise_for_status()

        soup = BeautifulSoup(
            response.text,
            "html.parser"
        )

        body_element = soup.find(
            "div",
            id="bbsContent"
        )

        body = (
            body_element.get_text(
                " ",
                strip=True
            )
            if body_element
            else ""
        )

        full_text = soup.get_text(
            " ",
            strip=True
        )

        published_at = parse_post_date(
            full_text
        )

        # ---------------------------------------------
        # Recommendation and view counts
        # ---------------------------------------------

        recommendations = None
        views = None

        metrics = re.search(
            r"추천\s*(\d+)\s*\|\s*조회\s*(\d+)",
            full_text
        )

        if metrics:

            recommendations = int(
                metrics.group(1)
            )

            views = int(
                metrics.group(2)
            )

        # ---------------------------------------------
        # Author extraction
        # ---------------------------------------------

        author = None

        # if published_at:

        #     korea_date = datetime.fromisoformat(
        #         published_at
        #     ).astimezone(KOREA_TZ)

        #     date_text = korea_date.strftime(
        #         "%Y.%m.%d %H:%M"
        #     )

        #     date_position = full_text.find(
        #         date_text
        #     )

        #     if date_position >= 0:

        #         after_date = full_text[
        #             date_position + len(date_text):
        #         ]

        #         author_match = re.match(
        #             r"\s*(.*?)\s*\([^)]*\)",
        #             after_date
        #         )

        #         if author_match:

        #             author = (
        #                 author_match.group(1).strip()
        #             )

        # ---------------------------------------------
        # Final record
        # ---------------------------------------------

        return {
            **post,
            "author": author,
            "published_at": published_at,
            "body": body,
            "recommendations": recommendations,
            "views": views,
            "source": "Daum Finance",
            "language": "ko",
            "scraped_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

    except requests.RequestException as error:

        print(
            f"  Post error {post['article_id']}: {error}"
        )

        return None


# =====================================================
# SAVE JSON
# =====================================================

def save_json(path, records):

    with open(
        path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            records,
            file,
            ensure_ascii=False,
            indent=2
        )


# =====================================================
# MAIN COLLECTION
# =====================================================

def main():

    all_raw_posts = []
    all_filtered_posts = []

    cutoff = get_cutoff()

    print("=" * 60)
    print("DAUM FINANCE SOCIAL DATA COLLECTION")
    print("Cutoff:", cutoff.isoformat())
    print("=" * 60)

    for ticker, stock_name in STOCKS.items():

        print(
            f"\nCollecting {stock_name} ({ticker})"
        )

        discovered = collect_list(
            ticker,
            stock_name
        )

        stock_raw = []
        stock_filtered = []

        missing_date = 0
        missing_body = 0
        outside_window = 0
        failed_posts = 0

        for index, post in enumerate(
            discovered,
            start=1
        ):

            print(
                f"  Fetching post {index}/{len(discovered)}:"
                f" {post['article_id']}"
            )

            record = collect_post(post)

            if record is None:

                failed_posts += 1
                time.sleep(0.3)
                continue

            # Preserve every successfully fetched record.
            stock_raw.append(record)

            if not record["published_at"]:

                missing_date += 1

                print(
                    "    EXCLUDED: Date not detected"
                )

                time.sleep(0.3)
                continue

            if not record["body"]:

                missing_body += 1

                print(
                    "    EXCLUDED: Empty body"
                )

                time.sleep(0.3)
                continue

            published = datetime.fromisoformat(
                record["published_at"]
            )

            if published < cutoff:

                outside_window += 1

                print(
                    "    EXCLUDED: Outside 10-day window"
                )

                time.sleep(0.3)
                continue

            stock_filtered.append(record)

            time.sleep(0.3)

        all_raw_posts.extend(stock_raw)
        all_filtered_posts.extend(stock_filtered)

        print("\n  STOCK DIAGNOSTICS")
        print("  Successfully fetched:", len(stock_raw))
        print("  Missing dates:", missing_date)
        print("  Missing bodies:", missing_body)
        print("  Outside date window:", outside_window)
        print("  Failed requests:", failed_posts)
        print("  Accepted:", len(stock_filtered))

    # =================================================
    # SAVE RAW AND FILTERED DATA SEPARATELY
    # =================================================

    raw_path = OUTPUT_DIR / "daum_all_raw.json"

    filtered_path = (
        OUTPUT_DIR / "daum_all_latest.json"
    )

    save_json(
        raw_path,
        all_raw_posts
    )

    save_json(
        filtered_path,
        all_filtered_posts
    )

    # =================================================
    # FINAL SUMMARY
    # =================================================

    print("\n" + "=" * 60)
    print("DAUM COLLECTION COMPLETED")
    print("=" * 60)

    print(
        "Total successfully fetched:",
        len(all_raw_posts)
    )

    print(
        "Total valid records:",
        len(all_filtered_posts)
    )

    print("Raw file:", raw_path)
    print("Filtered file:", filtered_path)

    print("\nPER-STOCK SUMMARY")

    for ticker, company in STOCKS.items():

        raw_count = sum(
            1
            for post in all_raw_posts
            if post["ticker"] == ticker
        )

        filtered_count = sum(
            1
            for post in all_filtered_posts
            if post["ticker"] == ticker
        )

        print(
            f"{company} ({ticker}): "
            f"Raw={raw_count}, "
            f"Valid={filtered_count}"
        )

    print("\nCOLLECTION NOTES")
    print("- Raw file contains successfully fetched posts.")
    print("- Filtered file contains posts within the date window.")
    print("- Board ticker is preserved; relevance filtering comes later.")
    print("- Only two list pages are currently collected per stock.")


if __name__ == "__main__":
    main()
