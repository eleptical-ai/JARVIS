"""Evidence-first fact-checking helpers for JARVIS.

Search results are leads, not proof. This module never labels a claim true/false
from snippets alone; it returns evidence, source diversity, and a cautious status.
"""
from __future__ import annotations

import re
from urllib.parse import urlsplit

MAX_CLAIM_CHARS = 1200
MAX_RESULTS_PER_QUERY = 5
PRIMARY_HINTS = (
    ".gov", ".gov.in", ".nic.in", ".edu", ".ac.in", "who.int",
    "un.org", "data.gov", "rbi.org.in", "mospi.gov.in", "pib.gov.in",
)


def _clean_claim(claim: object) -> str:
    if not isinstance(claim, str):
        raise ValueError("claim must be a string")
    claim = re.sub(r"\s+", " ", claim).strip()
    if not claim or len(claim) > MAX_CLAIM_CHARS:
        raise ValueError("claim must contain 1-1200 characters")
    return claim


def _host(url: str) -> str:
    try:
        host = (urlsplit(url).hostname or "").lower().rstrip(".")
    except (TypeError, ValueError):
        return ""
    return host[4:] if host.startswith("www.") else host


def _is_primary_hint(host: str) -> bool:
    return any(host == suffix.lstrip(".") or host.endswith(suffix if suffix.startswith(".") else "." + suffix)
               for suffix in PRIMARY_HINTS)


def _terms(text: str) -> set[str]:
    return {word.casefold() for word in re.findall(r"[\w'-]{3,}", text, flags=re.UNICODE)}


def assess_evidence(claim: str, results: list[dict]) -> dict:
    """Summarize search evidence without treating keyword overlap as proof."""
    claim_terms = _terms(claim)
    sources = []
    seen_urls = set()
    for item in results:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title", ""))[:300]
        url = str(item.get("url", ""))[:2000]
        snippet = str(item.get("snippet", ""))[:1000]
        host = _host(url)
        if not host or not url.startswith(("https://", "http://")) or url in seen_urls:
            continue
        seen_urls.add(url)
        evidence_text = title + " " + snippet
        overlap = len(claim_terms & _terms(evidence_text)) / max(1, len(claim_terms))
        sources.append({
            "title": title, "url": url, "domain": host,
            "snippet": snippet,
            "primary_source_candidate": _is_primary_hint(host),
            "claim_term_overlap": round(overlap, 3),
        })
    domains = {item["domain"] for item in sources}
    primary_count = sum(1 for item in sources if item["primary_source_candidate"])
    # A search snippet is not sufficient to establish truth or falsity. Status
    # deliberately stays cautious until a human/AI verifier opens and compares sources.
    if not sources:
        status = "insufficient_evidence"
    elif len(domains) < 2:
        status = "needs_cross_check"
    else:
        status = "evidence_found_review_required"
    return {
        "claim": claim,
        "status": status,
        "verdict": "unverified",
        "confidence": "not_assigned_from_search_snippets",
        "evidence_count": len(sources),
        "distinct_domains": len(domains),
        "primary_source_candidates": primary_count,
        "sources": sources,
        "limitations": [
            "Search snippets are leads, not proof; open the original sources and read their context.",
            "Domain suffixes are only hints and do not guarantee credibility.",
            "A lack of search results does not mean a claim is false.",
            "Opinions and value judgments may not be objectively fact-checkable.",
        ],
        "recommended_next_steps": [
            "Find the original/primary source and confirm its date, context, and methodology.",
            "Cross-check the central claim against at least one independent source.",
            "Check whether sources quote the same original report instead of independently confirming it.",
        ],
    }


def fact_check_claim(claim: str, *, search_fn=None, limit: int = 5) -> dict:
    """Search for a claim and return a cautious evidence pack; never fabricates sources."""
    claim = _clean_claim(claim)
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 10:
        raise ValueError("limit must be an integer from 1 to 10")
    if search_fn is None:
        # Late import avoids a module import cycle with the allow-listed tool registry.
        from jarvis_tool_registry import _web_search
        search_fn = _web_search
    queries = [claim, claim + " official source"]
    collected = []
    errors = []
    for query in queries:
        try:
            response = search_fn({"query": query[:200], "limit": min(limit, MAX_RESULTS_PER_QUERY)})
            items = response.get("results", []) if isinstance(response, dict) else []
            if isinstance(items, list):
                collected.extend(items)
        except Exception as exc:
            # Keep provider/network details out of public responses and logs.
            errors.append(type(exc).__name__)
    result = assess_evidence(claim, collected)
    result["search_queries_attempted"] = len(queries)
    result["search_errors"] = errors
    result["search_provider"] = "public web search"
    if errors and not collected:
        result["status"] = "search_unavailable"
    return result
