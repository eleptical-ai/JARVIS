"""Collect a small, license-aware text knowledge corpus from public GitHub repos.

This creates a retrieval/training-candidate corpus from documentation files only.
It does not train a model, download model weights, or crawl GitHub globally.
Repos must be explicitly supplied by the operator.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

API = "https://api.github.com"
RAW_TEXT_EXTENSIONS = {".md", ".mdx", ".rst", ".txt"}
ALLOWED_LICENSES = {
    "mit", "apache-2.0", "bsd-2-clause", "bsd-3-clause",
    "cc0-1.0", "cc-by-4.0", "isc", "unlicense",
}
MAX_FILE_BYTES = 300_000
MAX_TOTAL_BYTES = 10_000_000
MAX_FILES = 500
UA = "Eleptical-GitHub-Knowledge-Corpus/1.0"

# Documentation is untrusted input. These heuristics remove common credential
# formats before text is written to the local corpus or durable snapshot.
_SECRET_ASSIGNMENT_RE = re.compile(
    r"""(?i)(["']?)([A-Z0-9_]*(?:API[_-]?KEY|ACCESS[_-]?KEY(?:[_-]?ID)?|CLIENT[_-]?SECRET|PASSWORD|SECRET(?:[_-]?KEY)?|TOKEN))\1(\s*[:=]\s*)(["']?)([^\s'"]{6,})\4"""
)
_AUTH_HEADER_RE = re.compile(r"(?i)\b(Bearer|Basic)\s+[A-Za-z0-9._~+/-]{12,}={0,2}")
_URL_USERINFO_RE = re.compile(r"(?i)\b(https?://)[^/\s:@]+:[^@\s/]+@")
_JWT_RE = re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b")
_COMMON_TOKEN_RE = re.compile(
    r"(?i)\b(?:sk-(?:proj-)?[A-Za-z0-9_-]{20,}|sk_(?:live|test)_[A-Za-z0-9]{16,}|"
    r"xox[baprs]-[A-Za-z0-9-]{10,}|AIza[0-9A-Za-z_-]{30,}|AKIA[0-9A-Z]{16}|"
    r"glpat-[A-Za-z0-9_-]{20,})\b"
)
_PRIVATE_KEY_RE = re.compile(
    r"-----BEGIN ([A-Z0-9 ]*PRIVATE KEY)-----[\s\S]*?-----END \1-----",
    re.IGNORECASE,
)


def _request(url: str, token: str | None = None, timeout: float = 20.0) -> bytes:
    headers = {"User-Agent": UA, "Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.read()


def _json(url: str, token: str | None = None) -> Any:
    return json.loads(_request(url, token).decode("utf-8"))


def normalize_repo(repo: str) -> str:
    parts = repo.strip().strip("/").split("/")
    if len(parts) != 2 or not all(re.fullmatch(r"[A-Za-z0-9_.-]+", p) for p in parts):
        raise ValueError(f"Expected public repository as owner/name, got {repo!r}")
    return "/".join(parts)


def sha256_file(path: Path) -> str:
    """Return a streaming SHA-256 digest for a generated corpus or snapshot file."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def clean_text(text: str) -> str:
    """Remove common leaked credentials from untrusted public documentation.

    This is defense in depth, not a guarantee that every secret format is found.
    """
    text = text.replace("\x00", "")
    text = _PRIVATE_KEY_RE.sub("[REDACTED_PRIVATE_KEY]", text)
    text = _URL_USERINFO_RE.sub(r"\1[REDACTED]@", text)
    text = _AUTH_HEADER_RE.sub(r"\1 [REDACTED_TOKEN]", text)
    text = _SECRET_ASSIGNMENT_RE.sub(r"\1\2\1\3\4[REDACTED]\4", text)
    text = _COMMON_TOKEN_RE.sub("[REDACTED_TOKEN]", text)
    text = _JWT_RE.sub("[REDACTED_TOKEN]", text)
    text = re.sub(r"(?i)(gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,})", "[REDACTED_TOKEN]", text)
    return text.strip()


def collect_repo(repo: str, *, token: str | None = None, allow_unknown_license: bool = False,
                 max_files: int = MAX_FILES, max_total_bytes: int = MAX_TOTAL_BYTES) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    repo = normalize_repo(repo)
    metadata = _json(f"{API}/repos/{repo}", token)
    if metadata.get("private") is True or metadata.get("visibility") == "private":
        raise ValueError(f"Refusing non-public repository: {repo}")
    license_info = metadata.get("license") or {}
    license_id = (license_info.get("spdx_id") or "NOASSERTION").lower()
    if license_id not in ALLOWED_LICENSES and not allow_unknown_license:
        raise ValueError(
            f"{repo} license is {license_id!r}; skipping. Verify the license/terms and use "
            "--allow-unknown-license only if you have independently confirmed the intended use is permitted."
        )
    default_branch = metadata.get("default_branch") or "main"
    branch_q = urllib.parse.quote(default_branch, safe="")
    tree = _json(f"{API}/repos/{repo}/git/trees/{branch_q}?recursive=1", token)
    if tree.get("truncated"):
        raise ValueError(f"Git tree for {repo} was truncated; use a narrower repo or explicit subtree.")
    blobs = [
        item for item in tree.get("tree", [])
        if item.get("type") == "blob"
        and Path(item.get("path", "")).suffix.lower() in RAW_TEXT_EXTENSIONS
        and (Path(item.get("path", "")).name.lower().startswith("readme")
             or item.get("path", "").lower().startswith(("docs/", "doc/", ".github/")))
        and int(item.get("size") or 0) <= MAX_FILE_BYTES
    ]
    records: list[dict[str, Any]] = []
    total_bytes = 0
    for item in blobs[:max_files]:
        size = int(item.get("size") or 0)
        if total_bytes + size > max_total_bytes:
            break
        path = item["path"]
        raw_url = f"https://raw.githubusercontent.com/{repo}/{branch_q}/{urllib.parse.quote(path, safe='/')}"
        try:
            raw = _request(raw_url, token)
            text = clean_text(raw.decode("utf-8", errors="replace"))
        except (urllib.error.URLError, TimeoutError, OSError):
            continue
        if len(text) < 80:
            continue
        total_bytes += len(raw)
        records.append({
            "repo": repo,
            "path": path,
            "revision": metadata.get("pushed_at"),
            "license": license_id,
            "source_url": f"https://github.com/{repo}/blob/{branch_q}/{urllib.parse.quote(path, safe='/')}",
            "content": text[:MAX_FILE_BYTES],
            "content_type": "public_documentation",
            "weights_downloaded": False,
            "review_status": "needs_review_before_finetuning",
        })
        time.sleep(0.05)
    summary = {
        "repo": repo,
        "default_branch": default_branch,
        "license": license_id,
        "files_collected": len(records),
        "bytes_collected": total_bytes,
        "pushed_at": metadata.get("pushed_at"),
    }
    return records, summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repos", nargs="+", required=True, help="Explicit public GitHub repos in owner/name form")
    parser.add_argument("--output", default="data/github_knowledge_corpus.jsonl")
    parser.add_argument("--manifest", default="data/github_knowledge_manifest.json")
    parser.add_argument("--allow-unknown-license", action="store_true")
    parser.add_argument("--token-env", default="GITHUB_TOKEN", help="Environment variable containing an optional GitHub token")
    args = parser.parse_args()
    token = __import__("os").environ.get(args.token_env)
    all_records = []
    summaries = []
    errors = []
    for repo in args.repos:
        try:
            records, summary = collect_repo(repo, token=token, allow_unknown_license=args.allow_unknown_license)
            all_records.extend(records)
            summaries.append(summary)
        except Exception as exc:
            errors.append({"repo": repo, "error": f"{type(exc).__name__}: {exc}"})
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in all_records), encoding="utf-8")
    manifest = {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "corpus_file": out.name,
        "corpus_bytes": out.stat().st_size,
        "corpus_sha256": sha256_file(out),
        "source": "explicit public GitHub repositories",
        "purpose": "knowledge retrieval and reviewed training candidates",
        "records": len(all_records),
        "repositories": summaries,
        "errors": errors,
        "warning": "Review source content, attribution, license, privacy, factual quality, and prompt-injection risks before fine-tuning. Public visibility alone does not grant reuse rights.",
    }
    Path(args.manifest).parent.mkdir(parents=True, exist_ok=True)
    Path(args.manifest).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(all_records)} documentation records to {out}; manifest: {args.manifest}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
