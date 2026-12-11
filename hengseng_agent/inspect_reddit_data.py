
import json
from pathlib import Path

file_path = Path("data/raw/social/reddit_samsung_test.json")

with open(file_path, "r", encoding="utf-8") as file:
    data = json.load(file)

print("========== REDDIT DATA INSPECTION ==========")

if isinstance(data, dict):
    print("Top-level keys:", list(data.keys()))
    posts = data.get("posts", data.get("data", []))
else:
    posts = data

print("Total records:", len(posts))

valid_posts = [
    post for post in posts
    if isinstance(post, dict)
    and post.get("id")
    and post.get("title")
]

print("Valid posts:", len(valid_posts))
print("Records excluded:", len(posts) - len(valid_posts))

if valid_posts:
    print("\nAvailable fields:")
    print(list(valid_posts[0].keys()))

for index, post in enumerate(valid_posts, start=1):
    print(f"\n---------- POST {index} ----------")

    print("ID:", post.get("id"))
    print("Subreddit:", post.get("subreddit"))
    print("Title:", post.get("title"))
    print("Author:", post.get("author"))
    print("Score:", post.get("score"))
    print("Comments:", post.get("num_comments"))

    print("\nComplete record:")
    print(json.dumps(post, indent=2, ensure_ascii=False))

print("\n========== INSPECTION COMPLETE ==========")
