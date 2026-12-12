#!/usr/bin/env python3
"""Build a dated Hindi news feed from Google News RSS category searches."""
import json
import os
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

CATEGORIES = [
    ("haryana", "हरियाणा", "Haryana latest news"),
    ("india", "देश", "India national latest news"),
    ("schemes", "सरकारी योजनाएँ", "India government schemes latest announcements"),
    ("education", "शिक्षा", "India education exam university latest news"),
    ("jobs", "सरकारी नौकरी", "India government recruitment jobs results latest"),
    ("farmers", "किसान", "India agriculture farmers latest news"),
    ("sports", "खेल", "India sports latest news"),
]
BASE = "https://news.google.com/rss/search?q={}&hl=hi&gl=IN&ceid=IN:hi"
HEADERS = {"User-Agent": "AJDigitalPoint-NewsBot/1.0 (+https://amitjaglan251.github.io/aj-digital-point/)"}

def clean(value):
    return re.sub(r"\s+", " ", (value or "")).strip()

def fetch_category(key, label, query):
    url = BASE.format(urllib.parse.quote(query))
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as response:
        root = ET.fromstring(response.read())
    items = []
    for item in root.findall("./channel/item"):
        title = clean(item.findtext("title"))
        link = clean(item.findtext("link"))
        pub = clean(item.findtext("pubDate"))
        source_el = item.find("source")
        source = clean(source_el.text if source_el is not None else "")
        if not title or not link or not link.startswith("https://"):
            continue
        try:
            published = parsedate_to_datetime(pub).astimezone(timezone.utc).isoformat()
        except Exception:
            published = ""
        items.append({
            "id": re.sub(r"[^a-zA-Z0-9]", "", link)[-32:],
            "title": title,
            "url": link,
            "source": source or "Google News",
            "published": published,
            "category": key,
            "categoryName": label,
        })
        if len(items) >= 10:
            break
    return items

def main():
    all_items, errors = [], []
    for key, label, query in CATEGORIES:
        try:
            all_items.extend(fetch_category(key, label, query))
        except Exception as exc:
            errors.append({"category": key, "error": str(exc)[:180]})
        time.sleep(1)
    # Never replace a working feed with an empty file when every source fails.
    if not all_items:
        details = "; ".join(f"{e['category']}: {e['error']}" for e in errors)
        raise RuntimeError(
            "All news feeds failed; keeping the previous published JSON unchanged. "
            + (details or "No articles were returned.")
        )

    # Stable deduplication by URL and title; keep newest first.
    unique, seen = [], set()
    for item in sorted(all_items, key=lambda x: x["published"], reverse=True):
        marker = item["url"].split("&")[0]
        if marker in seen:
            continue
        seen.add(marker)
        unique.append(item)
    payload = {
        "updatedAt": datetime.now(timezone.utc).isoformat(),
        "timezone": "Asia/Kolkata",
        "categories": [{"id": k, "name": n} for k, n, _ in CATEGORIES],
        "news": unique[:70],
        "source": "Google News RSS; each item links to its publisher/story",
        "warnings": errors,
    }
    os.makedirs("data", exist_ok=True)
    with open("data/daily-news.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(f"Saved {len(payload['news'])} articles; category errors: {len(errors)}")

if __name__ == "__main__":
    main()
