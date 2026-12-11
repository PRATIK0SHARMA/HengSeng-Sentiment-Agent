
import json
from pathlib import Path
from datetime import datetime, timezone, timedelta

file_path = Path("data/raw/social/reddit_005930_latest.json")
raw_path = Path("data/raw/social/reddit_005930_raw.json")

with open(file_path, "r", encoding="utf-8") as file:
    posts = json.load(file)

with open(raw_path, "r", encoding="utf-8") as file:
    raw_posts = json.load(file)

cutoff = datetime.now(timezone.utc) - timedelta(days=10)
now = datetime.now(timezone.utc)

valid_dates = []
invalid_dates = []
outside_window = []

for post in posts:
    created_utc = post.get("created_utc")

    try:
        post_date = datetime.fromtimestamp(
            float(created_utc),
            tz=timezone.utc
        )

        valid_dates.append(post_date)

        if not (cutoff <= post_date <= now):
            outside_window.append(post)

    except (ValueError, TypeError, OSError):
        invalid_dates.append(post)

print("========== REDDIT FINAL VERIFICATION ==========")

print("Raw records:", len(raw_posts))
print("Filtered records:", len(posts))
print("Records with valid dates:", len(valid_dates))
print("Records with invalid dates:", len(invalid_dates))
print("Records outside 10-day window:", len(outside_window))

if valid_dates:
    print(
        "Oldest post (UTC):",
        min(valid_dates).isoformat()
    )
    print(
        "Newest post (UTC):",
        max(valid_dates).isoformat()
    )

print("\nSample filtered posts:")

for post in posts[:5]:
    print("\nTitle:", post.get("title"))
    print("Subreddit:", post.get("subreddit"))
    print("Created:", post.get("created_utc"))

print("\n========== FINAL STATUS ==========")

if posts and not invalid_dates and not outside_window:
    print("SUCCESS: All filtered records have valid dates.")
    print("SUCCESS: All filtered records are within the 10-day window.")
else:
    print("CHECK REQUIRED: Some records need further inspection.")

print("\n========== VERIFICATION COMPLETE ==========")


print("\n========== ALL FILTERED REDDIT POSTS ==========")

for index, post in enumerate(posts, start=1):
    print(f"\n{index}. {post.get('title', 'No title')}")
    print("Subreddit:", post.get("subreddit"))
    print("Score:", post.get("score"))
    print("Comments:", post.get("num_comments"))



print("\n========== BORDERLINE POST INSPECTION ==========")

review_numbers = [4, 5, 7, 8, 10, 20]

for number in review_numbers:
    post = posts[number - 1]

    print("\n" + "=" * 70)
    print(f"POST NUMBER: {number}")
    print("Title:", post.get("title"))
    print("Subreddit:", post.get("subreddit"))

    print("\nPOST BODY:")
    print(post.get("selftext", "No body available")[:1200])

    print("\nCOMMENTS:")

    for comment in post.get("comments", [])[:3]:
        if isinstance(comment, dict):
            print("-", comment.get("body", "")[:400])

print("\n========== INSPECTION COMPLETE ==========")


