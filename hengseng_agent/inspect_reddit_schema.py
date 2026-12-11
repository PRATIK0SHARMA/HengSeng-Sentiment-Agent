
import json
from pathlib import Path

file_path = Path("data/raw/social/reddit_samsung_comments_test.json")

with open(file_path, "r", encoding="utf-8") as file:
    data = json.load(file)

print("========== REDDIT SCHEMA CHECK ==========")

if isinstance(data, dict):
    print("Top-level keys:", list(data.keys()))
    posts = data.get("posts", data.get("data", []))
else:
    posts = data

valid_posts = [
    p for p in posts
    if isinstance(p, dict) and p.get("id")
]

print("Total valid posts:", len(valid_posts))

if valid_posts:
    post = valid_posts[0]

    print("\nAvailable post fields:")
    for key, value in post.items():
        print(f"{key}: {type(value).__name__}")

    print("\nFirst post data:")
    print(json.dumps(post, indent=2, ensure_ascii=False)[:5000])

    print("\nPossible comment fields:")
    for key, value in post.items():
        if "comment" in key.lower():
            print(key, "=", str(value)[:1000])

print("\n========== CHECK COMPLETE ==========")
