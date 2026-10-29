"""Prepare authorized, locally supplied video transcripts for Eleptical retrieval.

This tool never fetches YouTube URLs or downloads video/audio. The operator must
supply a transcript file and a source manifest documenting permission. It emits
attributed retrieval passages only; it does not invent Q&A pairs or train weights.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlparse

MAX_TRANSCRIPT_BYTES = 10 * 1024 * 1024
MAX_CHARS = 1_000_000
MAX_CHUNK_CHARS = 1200
OVERLAP_CHARS = 150


def _clean_transcript(raw: str) -> str:
    """Remove common VTT/SRT timing and markup while retaining spoken text."""
    lines = []
    for original in raw.replace("\ufeff", "").splitlines():
        line = original.strip()
        if not line or line == "WEBVTT" or line.startswith(("NOTE ", "STYLE", "REGION")):
            continue
        if re.fullmatch(r"\d+", line):
            continue
        if "-->" in line:
            continue
        line = re.sub(r"<[^>]{1,100}>", "", line)
        line = re.sub(r"\{\\[^}]{1,100}\}", "", line)
        line = re.sub(r"\s+", " ", line).strip()
        if line:
            lines.append(line)
    # Caption exports commonly repeat a line across adjacent timed cues.
    compact = []
    for line in lines:
        if not compact or compact[-1] != line:
            compact.append(line)
    return " ".join(compact).strip()


def _chunks(text: str):
    start = 0
    while start < len(text):
        end = min(len(text), start + MAX_CHUNK_CHARS)
        if end < len(text):
            boundary = text.rfind(" ", start, end)
            if boundary > start + MAX_CHUNK_CHARS // 2:
                end = boundary
        chunk = text[start:end].strip()
        if chunk:
            yield chunk
        if end >= len(text):
            break
        start = max(start + 1, end - OVERLAP_CHARS)


def prepare(transcript_path: Path, manifest_path: Path, output_path: Path) -> dict:
    if not transcript_path.is_file() or not manifest_path.is_file():
        raise ValueError("Transcript and source manifest must both be existing local files")
    size = transcript_path.stat().st_size
    if size <= 0 or size > MAX_TRANSCRIPT_BYTES:
        raise ValueError(f"Transcript must be between 1 byte and {MAX_TRANSCRIPT_BYTES} bytes")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict):
        raise ValueError("Manifest must be a JSON object")
    required = ("video_url", "title", "creator", "transcript_source",
                "permission_evidence", "license", "allowed_uses", "review_status")
    if any(not isinstance(manifest.get(k), str) or not manifest[k].strip()
           for k in required if k != "allowed_uses"):
        raise ValueError("Manifest is missing required non-empty source/permission fields")
    url = manifest["video_url"].strip()
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.netloc.lower() not in {
        "youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be"
    }:
        raise ValueError("video_url must be an HTTPS YouTube URL")
    if manifest.get("rights_verified") is not True:
        raise ValueError("Permission gate failed: manifest rights_verified must be true")
    uses = manifest.get("allowed_uses")
    if not isinstance(uses, list) or "retrieval" not in uses:
        raise ValueError("Permission gate failed: allowed_uses must include retrieval")
    if manifest.get("review_status") != "approved":
        raise ValueError("Source manifest review_status must be approved")
    text = _clean_transcript(transcript_path.read_text(encoding="utf-8"))
    if not text:
        raise ValueError("Transcript contains no usable text after cleanup")
    if len(text) > MAX_CHARS:
        raise ValueError(f"Clean transcript exceeds {MAX_CHARS} characters")
    digest = hashlib.sha256(transcript_path.read_bytes()).hexdigest()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    records = []
    for index, part in enumerate(_chunks(text)):
        records.append({
            "repo": "youtube-authorized",
            "path": f"{parsed.netloc}/{parsed.path.strip('/') or 'video'}#chunk-{index}",
            "source_url": url,
            "license": manifest["license"].strip(),
            "content": part,
            "title": manifest["title"].strip(),
            "creator": manifest["creator"].strip(),
            "transcript_source": manifest["transcript_source"].strip(),
            "permission_evidence": manifest["permission_evidence"].strip(),
            "transcript_sha256": digest,
            "source_review_status": "approved",
            "training_eligible": "model-training" in uses,
            "timestamp_note": "Source timestamps were removed by this basic text importer; consult original video for timing."
        })
    with output_path.open("w", encoding="utf-8") as out:
        for record in records:
            out.write(json.dumps(record, ensure_ascii=False) + "\n")
    return {"chunks_written": len(records), "transcript_sha256": digest,
            "output": str(output_path), "training_examples_created": 0,
            "weights_trained": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--transcript", type=Path, required=True,
                        help="authorized local .txt, .vtt, or .srt transcript")
    parser.add_argument("--manifest", type=Path, required=True,
                        help="reviewed JSON source/permission manifest")
    parser.add_argument("--output", type=Path, required=True,
                        help="output retrieval JSONL file")
    args = parser.parse_args()
    print(json.dumps(prepare(args.transcript, args.manifest, args.output), indent=2))


if __name__ == "__main__":
    main()
