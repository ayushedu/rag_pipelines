import requests
import trafilatura
import json
import re
import time

from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from pathlib import Path

BASE = "https://www.paulgraham.com"
INDEX = BASE + "/articles.html"

OUTPUT = Path("paul_graham_corpus/essays")
OUTPUT.mkdir(parents=True, exist_ok=True)

session = requests.Session()
session.headers.update({
    "User-Agent": "PersonalResearchCorpus/1.0"
})

# Get essay index
response = session.get(INDEX, timeout=30)
response.raise_for_status()

soup = BeautifulSoup(response.text, "html.parser")

essays = {}

# Discover essay links
for a in soup.find_all("a", href=True):
    url = urljoin(INDEX, a["href"])
    parsed = urlparse(url)

    if parsed.netloc not in {
        "www.paulgraham.com",
        "paulgraham.com"
    }:
        continue

    if not parsed.path.endswith(".html"):
        continue

    if parsed.path in {
        "/articles.html",
        "/index.html",
        "/rss.html"
    }:
        continue

    title = a.get_text(" ", strip=True)

    if not title:
        img = a.find("img")
        title = img.get("alt", "") if img else ""

    if not title:
        continue

    essays[url] = title

print(f"Found {len(essays)} essay links")

metadata = []

# Download and extract essays
for i, (url, title) in enumerate(essays.items(), 1):

    try:
        print(f"[{i}/{len(essays)}] {title}")

        response = session.get(url, timeout=30)
        response.raise_for_status()

        downloaded = response.text

        text = trafilatura.extract(
            downloaded,
            include_comments=False,
            include_tables=True,
            favor_precision=True
        )

        if not text or len(text) < 200:
            print("  Skipping: insufficient extracted text")
            continue

        info = trafilatura.extract_metadata(downloaded)

        if info and info.title:
            title = info.title

        slug = urlparse(url).path.split("/")[-1]
        filename = re.sub(
            r"[^a-zA-Z0-9_-]",
            "_",
            slug.replace(".html", "")
        )

        filepath = OUTPUT / f"{filename}.txt"

        filepath.write_text(
            f"Title: {title}\n"
            f"URL: {url}\n"
            f"Date: {info.date if info else ''}\n\n"
            f"{text}\n",
            encoding="utf-8"
        )

        metadata.append({
            "title": title,
            "url": url,
            "date": info.date if info else None,
            "filename": str(filepath),
        })

        time.sleep(0.5)

    except Exception as e:
        print(f"  Error: {e}")

# Save metadata
with open("paul_graham_corpus/metadata.json", "w") as f:
    json.dump(metadata, f, indent=2)

print(f"\nDownloaded {len(metadata)} essays")

