
import re

file_path = "data/raw/social/daum_discussion_list.html"

with open(file_path, "r", encoding="utf-8") as file:
    html = file.read()

print("HTML length:", len(html))

print("\n========== SCRIPT SOURCES ==========")

scripts = re.findall(r'<script[^>]+src=["\']([^"\']+)', html)

for script in scripts:
    print(script)

print("\n========== API / TALK REFERENCES ==========")

patterns = [
    r'https?://[^"\']+',
    r'[^"\']*(?:api|talk|discussion|board)[^"\']*'
]

found = set()

for pattern in patterns:
    for match in re.findall(pattern, html, re.IGNORECASE):
        if any(word in match.lower() for word in ["api", "talk", "discussion", "board"]):
            found.add(match[:500])

for item in sorted(found):
    print(item)
