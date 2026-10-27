"""Discover a bounded set of public GitHub repositories for Eleptical knowledge ingestion.

This is topic/search-based sampling, not a crawl of all GitHub. Search results are
metadata only; the collector separately checks each repository license before
collecting docs. GitHub API rate limits apply.
"""
from __future__ import annotations
import argparse, json, os, time, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = "https://api.github.com/search/repositories"
UA = "Eleptical-GitHub-Discovery/1.0"
ALLOWED_LICENSES = {"mit", "apache-2.0", "bsd-2-clause", "bsd-3-clause", "cc0-1.0", "cc-by-4.0", "isc", "unlicense"}

def search_repositories(query: str, limit: int, token: str | None):
    params = urllib.parse.urlencode({"q": query, "sort": "stars", "order": "desc", "per_page": min(limit, 100)})
    headers = {"User-Agent": UA, "Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(API + "?" + params, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as response:
        return json.loads(response.read().decode("utf-8"))

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--topics", nargs="+", default=["llm", "machine-learning", "deep-learning", "artificial-intelligence", "generative-ai", "natural-language-processing", "computer-vision", "agents", "robotics", "data-science", "python", "javascript", "rust", "cybersecurity", "education"])
    p.add_argument("--per-topic", type=int, default=20)
    p.add_argument("--max-repos", type=int, default=100)
    p.add_argument("--output", default="data/eleptical_github_repo_candidates.json")
    args = p.parse_args()
    if not 1 <= args.per_topic <= 100 or not 1 <= args.max_repos <= 500:
        raise SystemExit("per-topic must be 1..100 and max-repos 1..500")
    token = os.getenv("GITHUB_TOKEN")
    repos, errors = {}, []
    for topic in args.topics:
        query = f"topic:{topic} archived:false fork:false"
        try:
            data = search_repositories(query, args.per_topic, token)
            for item in data.get("items", []):
                slug = item.get("full_name")
                if not slug or item.get("archived") or item.get("fork"):
                    continue
                license_id = ((item.get("license") or {}).get("spdx_id") or "NOASSERTION").lower()
                if license_id not in ALLOWED_LICENSES:
                    continue
                repos[slug] = {
                    "repo": slug, "url": item.get("html_url"), "description": item.get("description"),
                    "stars": item.get("stargazers_count", 0), "language": item.get("language"),
                    "license": license_id, "topics": item.get("topics", []),
                    "source": "GitHub Search API", "metadata_only": True
                }
        except Exception as exc:
            errors.append({"topic": topic, "error": f"{type(exc).__name__}: {exc}"})
        # Search every requested topic before applying the global cap so later
        # topics are not starved by the first few popular categories.
        time.sleep(1.1)
    ranked = sorted(repos.values(), key=lambda r: (-r["stars"], r["repo"].lower()))[:args.max_repos]
    out = {
        "schema_version": 1, "generated_at": datetime.now(timezone.utc).isoformat(),
        "discovery_method": "bounded GitHub topic search", "topics": args.topics,
        "repositories_count": len(ranked), "repositories": ranked, "errors": errors,
        "coverage_note": "Not all GitHub repositories. Search results are bounded and ranked; license metadata can be absent or imperfect. Re-check license and content before reuse."
    }
    path = Path(args.output); path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Discovered {len(ranked)} candidate repositories (metadata only) into {path}")
    return 1 if errors else 0

if __name__ == "__main__":
    raise SystemExit(main())
