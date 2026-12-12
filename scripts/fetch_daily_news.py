#!/usr/bin/env python3
"""Build a fresh Hindi news feed from Google News RSS with retries and safe publishing."""
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

CATEGORIES = [
    ("haryana", "हरियाणा", "हरियाणा समाचार"),
    ("india", "देश", "भारत राष्ट्रीय समाचार"),
    ("schemes", "सरकारी योजनाएँ", "भारत सरकारी योजनाएं"),
    ("education", "शिक्षा", "भारत शिक्षा परीक्षा विश्वविद्यालय"),
    ("jobs", "सरकारी नौकरी", "भारत सरकारी नौकरी भर्ती परिणाम"),
    ("farmers", "किसान", "भारत किसान कृषि"),
    ("sports", "खेल", "भारत खेल"),
]
BASE = "https://news.google.com/rss/search?q={}&hl=hi&gl=IN&ceid=IN:hi"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; AJDigitalPointNewsBot/1.1; +https://amitjaglan251.github.io/aj-digital-point/)",
    "Accept": "application/rss+xml, application/xml, text/xml, */*",
}
MAX_AGE_DAYS = 14
MAX_ITEMS_PER_CATEGORY = 10
RETRIES = 3


def clean(value):
    return re.sub(r"\\s+", " ", (value or "")).strip()


def fetch_xml(url):
    last_error = None
    for attempt in range(RETRIES):
        try:
            request = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(request, timeout=30) as response:
                body = response.read()
            return ET.fromstring(body)
        except (urllib.error.URLError, TimeoutError, ET.ParseError, OSError) as exc:
            last_error = exc
            if attempt < RETRIES - 1:
                time.sleep(2 ** attempt)
    raise RuntimeError(f"RSS request failed after {RETRIES} attempts: {last_error}")


def fetch_category(key, label, query):
    # Restrict the search window so old headlines are not presented as today's news.
    search_query = f"{query} when:7d"
    url = BASE.format(urllib.parse.quote(search_query))
    root = fetch_xml(url)
    items = []
    cutoff = datetime.now(timezone.utc) - timedelta(days=MAX_AGE_DAYS)

    for item in root.findall("./channel/item"):
        title = clean(item.findtext("title"))
        link = clean(item.findtext("link"))
        pub = clean(item.findtext("pubDate"))
        source_el = item.find("source")
        source = clean(source_el.text if source_el is not None else "")
        if not title or not link or not link.startswith("https://"):
            continue
        try:
            published_dt = parsedate_to_datetime(pub)
            if published_dt.tzinfo is None:
                published_dt = published_dt.replace(tzinfo=timezone.utc)
            published_dt = published_dt.astimezone(timezone.utc)
        except (TypeError, ValueError, OverflowError):
            continue
        if published_dt < cutoff or published_dt > datetime.now(timezone.utc) + timedelta(hours=12):
            continue

        items.append({
            "id": re.sub(r"[^a-zA-Z0-9]", "", link)[-40:] or str(len(items)),
            "title": title,
            "url": link,
            "source": source or "Google News",
            "published": published_dt.isoformat(),
            "category": key,
            "categoryName": label,
        })
        if len(items) >= MAX_ITEMS_PER_CATEGORY:
            break
    return items


def main():
    all_items, errors = [], []
    for key, label, query in CATEGORIES:
        try:
            found = fetch_category(key, label, query)
            all_items.extend(found)
            if not found:
                errors.append({"category": key, "error": "No recent valid articles returned"})
        except Exception as exc:
            errors.append({"category": key, "error": str(exc)[:240]})
        time.sleep(1)

    # Fail safely: never replace a working feed with an empty or stale response.
    if not all_items:
        details = "; ".join(f"{e['category']}: {e['error']}" for e in errors)
        raise RuntimeError(
            "No recent news articles were fetched; previous published JSON is unchanged. "
            + (details or "No articles were returned.")
        )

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
        "categories": [{"id": key, "name": name} for key, name, _ in CATEGORIES],
        "news": unique[:70],
        "source": "Google News RSS; article links open the publisher's story",
        "warnings": errors,
    }
    os.makedirs("data", exist_ok=True)
    output_path = "data/daily-news.json"
    temp_path = output_path + ".tmp"
    with open(temp_path, "w", encoding="utf-8") as output:
        json.dump(payload, output, ensure_ascii=False, indent=2)
        output.write("\\n")
    os.replace(temp_path, output_path)
    print(f"Published {len(payload['news'])} recent articles across {len({x['category'] for x in unique})} categories.")
    if errors:
        print("Category warnings: " + json.dumps(errors, ensure_ascii=False))


if __name__ == "__main__":
    main()
