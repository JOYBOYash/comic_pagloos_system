"""Fetch live Google Trends India (geo=IN) RSS feed for PCU ideation.

Usage:
  python carousel/scripts/pcu_trends.py [--limit 20] [--json <path>]
"""
import json
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

RSS_URL = "https://trends.google.com/trending/rss?geo=IN"
NS = {"ht": "https://trends.google.com/trending/rss"}


def fetch_india_trends(limit: int = 20) -> list[dict]:
    req = urllib.request.Request(
        RSS_URL,
        headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        xml_bytes = resp.read()

    root = ET.fromstring(xml_bytes)
    items = []
    for item in root.findall("./channel/item")[:limit]:
        title = (item.findtext("title") or "").strip()
        traffic = (item.findtext("ht:approx_traffic", namespaces=NS) or "").strip()
        pub_date = (item.findtext("pubDate") or "").strip()
        news = []
        for ni in item.findall("ht:news_item", namespaces=NS):
            nt = (ni.findtext("ht:news_item_title", namespaces=NS) or "").strip()
            nsrc = (ni.findtext("ht:news_item_source", namespaces=NS) or "").strip()
            if nt:
                news.append(f"{nt} ({nsrc})" if nsrc else nt)
        items.append(
            {
                "trend": title,
                "traffic": traffic,
                "pub_date": pub_date,
                "news": news[:3],
            }
        )
    return items


def main(argv):
    limit = 20
    out_json = None
    i = 0
    while i < len(argv):
        if argv[i] == "--limit" and i + 1 < len(argv):
            limit = int(argv[i + 1])
            i += 2
        elif argv[i] == "--json" and i + 1 < len(argv):
            out_json = Path(argv[i + 1])
            i += 2
        else:
            i += 1

    trends = fetch_india_trends(limit=limit)
    if out_json:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(trends, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Saved {len(trends)} trends -> {out_json}")
    else:
        print(f"Top {len(trends)} Google Trends India (geo=IN):\n")
        for idx, t in enumerate(trends, 1):
            print(f"{idx:2d}. {t['trend']} [{t['traffic']}]")
            for n in t["news"]:
                print(f"      - {n}")


if __name__ == "__main__":
    main(sys.argv[1:])
