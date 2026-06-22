"""Fetch papers from the arXiv API and save to papers.json.
Run this script before training: python data/fetch_arxiv.py
"""
import json
import time
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path

DATA_DIR = Path(__file__).parent

CATEGORIES = [
    "cs.LG", "cs.CL", "cs.CV", "cs.AI", "cs.IR",
    "stat.ML", "quant-ph", "q-bio.BM", "math.ST",
]

def fetch_category(category, max_results=60):
    params = {
        "search_query": f"cat:{category}",
        "start": 0,
        "max_results": max_results,
        "sortBy": "relevance",
        "sortOrder": "descending",
    }
    url = "http://export.arxiv.org/api/query?" + urllib.parse.urlencode(params)

    try:
        with urllib.request.urlopen(url, timeout=30) as resp:
            data = resp.read()
    except Exception as e:
        print(f"  Request failed: {e}")
        return []

    ns = {"a": "http://www.w3.org/2005/Atom"}
    root = ET.fromstring(data)
    papers = []

    for entry in root.findall("a:entry", ns):
        pid  = entry.find("a:id", ns)
        title = entry.find("a:title", ns)
        abstract = entry.find("a:summary", ns)
        published = entry.find("a:published", ns)
        author_nodes = entry.findall("a:author", ns)

        if not (pid and title and abstract):
            continue

        authors = [
            a.find("a:name", ns).text
            for a in author_nodes
            if a.find("a:name", ns) is not None
        ]

        papers.append({
            "id": pid.text.split("/abs/")[-1],
            "title": " ".join(title.text.split()),
            "abstract": " ".join(abstract.text.split()),
            "authors": authors[:5],
            "year": published.text[:4] if published is not None else "2023",
            "category": category,
        })

    return papers


def main():
    all_papers = []
    for cat in CATEGORIES:
        print(f"Fetching {cat}...")
        papers = fetch_category(cat, max_results=60)
        all_papers.extend(papers)
        print(f"  Got {len(papers)} papers")
        time.sleep(4)

    seen, unique = set(), []
    for p in all_papers:
        if p["id"] not in seen:
            seen.add(p["id"])
            unique.append(p)

    out = DATA_DIR / "papers.json"
    with open(out, "w") as f:
        json.dump(unique, f, indent=2)
    print(f"\nSaved {len(unique)} unique papers to {out}")


if __name__ == "__main__":
    main()
