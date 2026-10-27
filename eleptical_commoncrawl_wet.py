"""Process already-downloaded Common Crawl WET files into a bounded retrieval corpus.

This does not download the Internet or grant training rights. WET records may
contain copyrighted or sensitive material; output is explicitly marked
unknown-license and retrieval-only pending review. Uses only Python stdlib.
"""
from __future__ import annotations
import argparse, gzip, hashlib, json, re
from pathlib import Path
from urllib.parse import urlparse

def records(path: Path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8", errors="replace") as stream:
        headers = None
        body = []
        in_body = False
        for line in stream:
            if line.startswith("WARC/"):
                if headers and body:
                    yield headers, "".join(body)
                headers, body, in_body = {}, [], False
                continue
            if headers is None:
                continue
            if not in_body:
                if line in ("\n", "\r\n"):
                    in_body = True
                elif ":" in line:
                    key, value = line.split(":", 1)
                    headers[key.strip().lower()] = value.strip()
            else:
                body.append(line)
        if headers and body:
            yield headers, "".join(body)

def process(paths, output: Path, max_records=1000, max_chars=20000, min_chars=300, allow_hosts=None):
    if not 1 <= max_records <= 100000 or not 1000 <= max_chars <= 100000 or not 100 <= min_chars <= max_chars:
        raise ValueError("invalid record/text limits")
    allow = {h.lower() for h in (allow_hosts or [])}
    seen, saved, scanned = set(), 0, 0
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as out:
        for path in paths:
            for headers, text in records(Path(path)):
                scanned += 1
                if headers.get("warc-type", "response") not in ("response", "conversion"):
                    continue
                url = headers.get("warc-target-uri", "")
                parsed = urlparse(url)
                if parsed.scheme not in ("http", "https") or not parsed.hostname:
                    continue
                if allow and parsed.hostname.lower() not in allow:
                    continue
                text = re.sub(r"\s+", " ", text).strip()
                if len(text) < min_chars:
                    continue
                text = text[:max_chars]
                digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
                if digest in seen:
                    continue
                seen.add(digest)
                row = {
                    "repo": "common-crawl",
                    "path": url,
                    "source_url": url,
                    "license": "unknown",
                    "license_status": "unverified",
                    "content": text,
                    "content_sha256": digest,
                    "source_archive": Path(path).name,
                    "purpose": "retrieval_only_pending_rights_review"
                }
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
                saved += 1
                if saved >= max_records:
                    return {"records_scanned": scanned, "pages_saved": saved, "output": str(output)}
    return {"records_scanned": scanned, "pages_saved": saved, "output": str(output)}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", action="append", required=True, help="Local .wet or .wet.gz file; repeatable")
    ap.add_argument("--output", default="data/commoncrawl_retrieval.jsonl")
    ap.add_argument("--max-records", type=int, default=1000)
    ap.add_argument("--max-chars", type=int, default=20000)
    ap.add_argument("--min-chars", type=int, default=300)
    ap.add_argument("--allow-host", action="append", default=[], help="Optional exact hostname allowlist; repeatable")
    args=ap.parse_args()
    print(json.dumps(process(args.input, Path(args.output), args.max_records, args.max_chars, args.min_chars, args.allow_host), indent=2))
if __name__=="__main__": main()
