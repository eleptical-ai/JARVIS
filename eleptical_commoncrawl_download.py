"""Download a bounded subset of Common Crawl WET files for local retrieval.

This does not download the full Common Crawl archive or train model weights.
The archive is huge; this tool enforces per-file and total-byte budgets, saves
the selected manifest, and keeps raw downloaded files outside Git by default.
"""
from __future__ import annotations
import argparse, gzip, json, random, shutil, time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = "https://data.commoncrawl.org/"
UA = "ElepticalResearchBot/0.1 (+https://github.com/vivekshende812/JARVIS)"

def download(url: str, dest: Path, *, max_bytes: int, timeout: int = 45) -> int:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = Request(url, headers={"User-Agent": UA})
    with urlopen(req, timeout=timeout) as response:
        length = response.headers.get("Content-Length")
        if length and int(length) > max_bytes:
            raise ValueError(f"file exceeds byte budget ({length} > {max_bytes})")
        total = 0
        with dest.open("wb") as out:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                if total > max_bytes:
                    out.close()
                    dest.unlink(missing_ok=True)
                    raise ValueError("download exceeded byte budget")
                out.write(chunk)
    return total

def run(crawl: str, output_dir: Path, *, max_files: int = 1, max_file_bytes: int = 300_000_000,
        max_total_bytes: int = 500_000_000, seed: int = 42) -> dict:
    if not crawl.startswith("CC-MAIN-") or not crawl[8:].replace("-", "").isalnum():
        raise ValueError("crawl must look like CC-MAIN-2026-43")
    if not 1 <= max_files <= 10 or not 1_000_000 <= max_file_bytes <= 1_000_000_000:
        raise ValueError("max-files must be 1..10 and max-file-bytes 1MB..1GB")
    if not max_file_bytes <= max_total_bytes <= 5_000_000_000:
        raise ValueError("max-total-bytes must be between max-file-bytes and 5GB")
    output_dir.mkdir(parents=True, exist_ok=True)
    index_url = f"{BASE}crawl-data/{crawl}/wet.paths.gz"
    index_path = output_dir / "wet.paths.gz"
    if not index_path.exists():
        download(index_url, index_path, max_bytes=200_000_000)
    with gzip.open(index_path, "rt", encoding="utf-8", errors="replace") as stream:
        paths = [line.strip() for line in stream if line.strip().endswith(".warc.wet.gz")]
    if not paths:
        raise RuntimeError("No WET paths found in crawl index")
    rng = random.Random(seed)
    rng.shuffle(paths)
    manifest = {"crawl": crawl, "index_url": index_url, "selected": [], "skipped": []}
    total = 0
    for remote_path in paths:
        if len(manifest["selected"]) >= max_files:
            break
        name = Path(remote_path).name
        dest = output_dir / name
        try:
            # Check file size before a full transfer where the server exposes it.
            req = Request(BASE + remote_path, method="HEAD", headers={"User-Agent": UA})
            with urlopen(req, timeout=20) as response:
                length = int(response.headers.get("Content-Length", "0") or 0)
            if length and length > max_file_bytes:
                manifest["skipped"].append({"path": remote_path, "reason": "file_too_large", "bytes": length})
                continue
            if total + length > max_total_bytes:
                manifest["skipped"].append({"path": remote_path, "reason": "total_budget"})
                continue
            size = download(BASE + remote_path, dest, max_bytes=min(max_file_bytes, max_total_bytes-total))
            total += size
            manifest["selected"].append({"path": remote_path, "local_path": str(dest), "bytes": size})
            time.sleep(0.5)
        except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
            manifest["skipped"].append({"path": remote_path, "reason": str(exc)[:240]})
    manifest["downloaded_bytes"] = total
    manifest["note"] = "Bounded subset only; source rights remain unverified; retrieval/review only until independently cleared."
    (output_dir / "download-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--crawl", default="CC-MAIN-2026-43")
    ap.add_argument("--output-dir", default="data/commoncrawl-download")
    ap.add_argument("--max-files", type=int, default=1)
    ap.add_argument("--max-file-bytes", type=int, default=300_000_000)
    ap.add_argument("--max-total-bytes", type=int, default=500_000_000)
    ap.add_argument("--seed", type=int, default=42)
    args=ap.parse_args()
    print(json.dumps(run(args.crawl, Path(args.output_dir), max_files=args.max_files,
                         max_file_bytes=args.max_file_bytes, max_total_bytes=args.max_total_bytes, seed=args.seed),
                     indent=2))
if __name__ == "__main__": main()
