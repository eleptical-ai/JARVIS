"""Fetch bounded Wikipedia article summaries into Eleptical's retrieval JSONL.

Uses the public MediaWiki REST API, not HTML scraping. This creates retrieval
records only; it does not fine-tune a model. Preserve CC BY-SA attribution and
check current Wikimedia access policies before large-scale collection.
"""
from __future__ import annotations
import argparse
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API_ROOT = "https://{lang}.wikipedia.org/w/rest.php/v1"
USER_AGENT = "JARVIS-Eleptical-KnowledgeBot/1.1 (https://github.com/vivekshende812/JARVIS; low-volume educational retrieval)"
LICENSE = "CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/)"


def request_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=20) as response:
                if response.status != 200:
                    raise RuntimeError(f"Wikipedia API returned HTTP {response.status}")
                payload = response.read(2_000_000)
            return json.loads(payload.decode("utf-8"))
        except urllib.error.HTTPError as exc:
            if exc.code not in {429, 500, 502, 503, 504} or attempt == 3:
                raise
            try:
                delay = float(exc.headers.get("Retry-After", ""))
            except (TypeError, ValueError):
                delay = 2 ** (attempt + 1)
            time.sleep(max(1.0, min(delay, 30.0)))
    raise RuntimeError("Wikipedia API retry loop exhausted")

def search_titles(topic: str, lang: str = "en", limit: int = 5) -> list[str]:
    if not re.fullmatch(r"[a-z]{2,12}", lang):
        raise ValueError("language must be a Wikipedia language code, e.g. en or hi")
    limit = max(1, min(int(limit), 10))
    query = urllib.parse.urlencode({"q": topic, "limit": limit})
    data = request_json(f"{API_ROOT.format(lang=lang)}/search/page?{query}")
    return [item["title"] for item in data.get("pages", []) if isinstance(item.get("title"), str)]


def fetch_summary(title: str, lang: str = "en") -> dict:
    if not re.fullmatch(r"[a-z]{2,12}", lang):
        raise ValueError("language must be a Wikipedia language code, e.g. en or hi")
    encoded = urllib.parse.quote(title.replace(" ", "_"), safe="()_,-")
    data = request_json(f"{API_ROOT.format(lang=lang)}/page/{encoded}/bare")
    summary = data.get("description", "")
    # The REST /page/{title} endpoint provides the article source and metadata.
    article = request_json(f"{API_ROOT.format(lang=lang)}/page/{encoded}")
    source = article.get("source", "")
    # Remove wiki markup conservatively; this output is retrieval content, not a full dump.
    source = re.sub(r"<!--.*?-->", " ", source, flags=re.S)
    source = re.sub(r"\[\[(?:[^\]|]*\|)?([^\]]+)\]\]", r"\1", source)
    source = re.sub(r"\[https?://[^ ]+\s+([^\]]+)\]", r"\1", source)
    source = re.sub(r"\{\{[^{}]*\}\}", " ", source)
    source = re.sub(r"<[^>]+>", " ", source)
    source = re.sub(r"'{2,5}", "", source)
    source = re.sub(r"^=+.*?=+\s*$", " ", source, flags=re.M)
    source = re.sub(r"\s+", " ", source).strip()
    if not source:
        raise ValueError(f"No usable article text returned for {title!r}")
    canonical = article.get("html_url") or f"https://{lang}.wikipedia.org/wiki/{encoded}"
    page_title = article.get("title") or title
    license_data = article.get("license") if isinstance(article.get("license"), dict) else {}
    license_title = license_data.get("title") if isinstance(license_data.get("title"), str) else ""
    license_url = license_data.get("url") if isinstance(license_data.get("url"), str) else ""
    license_verified = bool(license_title and license_url)
    license_value = f"{license_title} ({license_url})" if license_verified else "License metadata missing from API response; manual review required"
    return {"repo": "wikipedia", "path": f"{lang}/{page_title}", "source_url": canonical,
            "license": license_value, "license_title": license_title, "license_url": license_url,
            "license_metadata_verified": license_verified,
            "content": (f"Article: {page_title}. Description: {summary}. " + source)[:200_000],
            "creator": "Wikipedia contributors", "source_type": "MediaWiki REST API article source",
            "language": lang, "retrieval_only": True, "training_eligible": False,
            "attribution_required": True}


def ingest(topics: list[str], output: str, lang: str = "en", per_topic: int = 3, delay: float = 0.2) -> int:
    rows: dict[str, dict] = {}
    for topic in topics:
        for title in search_titles(topic, lang, per_topic):
            key = f"{lang}:{title.casefold()}"
            if key in rows:
                continue
            rows[key] = fetch_summary(title, lang)
            time.sleep(max(0.0, min(delay, 2.0)))
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as handle:
        for row in rows.values():
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    return len(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--topic", action="append", required=True, help="Topic to search; repeat for multiple topics")
    parser.add_argument("--language", default="en", help="Wikipedia language code, e.g. en or hi")
    parser.add_argument("--per-topic", type=int, default=3, help="Maximum pages per topic (1-10)")
    parser.add_argument("--delay", type=float, default=0.2, help="Delay between article requests, seconds")
    parser.add_argument("--output", default="data/wikipedia-retrieval.jsonl")
    parser.add_argument("--index-db", default="", help="Optional SQLite DB path; indexes output after fetching")
    args = parser.parse_args()
    count = ingest(args.topic, args.output, args.language, args.per_topic, args.delay)
    print(f"Saved {count} Wikipedia retrieval records to {args.output}; no model weights trained.")
    if args.index_db:
        from eleptical_knowledge_search import index_jsonl
        print(f"Indexed {index_jsonl(args.output, args.index_db)} chunks into {args.index_db}")

if __name__ == "__main__":
    main()
