"""Free-first, read-only Google Drive importer for Eleptical.

Uses a user-supplied OAuth access token; never stores or refreshes credentials.
Imports only supported text files from one explicitly selected Drive folder.
Imported material is staged for review, not automatically used for model training.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen

API = "https://www.googleapis.com/drive/v3"
MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_PAGES = 20
ALLOWED_MIME = {
    "text/plain": "text",
    "text/markdown": "text",
    "text/csv": "text",
    "application/json": "text",
    "application/x-ndjson": "text",
    "application/vnd.google-apps.document": "gdoc",
    "application/vnd.google-apps.spreadsheet": "sheet",
}
FOLDER_ID_RE = re.compile(r"^[A-Za-z0-9_-]{5,200}$")


class DriveImportError(RuntimeError):
    """A safe, user-actionable Drive import error."""


def _token(value: str | None = None) -> str:
    token = value or os.getenv("ELEPTICAL_GOOGLE_DRIVE_ACCESS_TOKEN", "")
    if not token or any(ch.isspace() for ch in token):
        raise DriveImportError(
            "Set ELEPTICAL_GOOGLE_DRIVE_ACCESS_TOKEN using a user-authorized OAuth token."
        )
    return token


def _request(url: str, token: str, *, timeout: int = 20, max_bytes: int = MAX_FILE_BYTES) -> bytes:
    req = Request(url, headers={"Authorization": "Bearer " + token, "Accept": "application/json, text/plain, text/csv"})
    try:
        with urlopen(req, timeout=timeout) as response:
            data = response.read(max_bytes + 1)
    except HTTPError as exc:
        if exc.code in (401, 403):
            raise DriveImportError("Google Drive denied access. Check OAuth consent and read-only Drive scope.") from exc
        if exc.code == 404:
            raise DriveImportError("The selected Drive folder or file was not found or is not accessible.") from exc
        raise DriveImportError("Google Drive request failed (HTTP %s)." % exc.code) from exc
    except (URLError, TimeoutError, OSError) as exc:
        raise DriveImportError("Google Drive is unreachable; check network and retry.") from exc
    if len(data) > max_bytes:
        raise DriveImportError("File exceeds the configured %s-byte import limit." % max_bytes)
    return data


def list_folder(folder_id: str, *, token: str | None = None, page_size: int = 100) -> list[dict]:
    """List supported files in one explicit folder; never crawls the whole Drive."""
    if not isinstance(folder_id, str) or not FOLDER_ID_RE.fullmatch(folder_id):
        raise ValueError("A valid explicit Google Drive folder ID is required.")
    if isinstance(page_size, bool) or not isinstance(page_size, int) or not 1 <= page_size <= 1000:
        raise ValueError("page_size must be between 1 and 1000.")
    bearer = _token(token)
    files: list[dict] = []
    page_token = None
    for _ in range(MAX_PAGES):
        params = {
            "q": "'" + folder_id + "' in parents and trashed = false",
            "pageSize": str(page_size),
            "orderBy": "name",
            "fields": "nextPageToken,files(id,name,mimeType,size,modifiedTime,md5Checksum,webViewLink)",
            "supportsAllDrives": "true",
            "includeItemsFromAllDrives": "true",
        }
        if page_token:
            params["pageToken"] = page_token
        raw = _request(API + "/files?" + urlencode(params), bearer)
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise DriveImportError("Google Drive returned invalid metadata.") from exc
        if not isinstance(payload, dict) or not isinstance(payload.get("files", []), list):
            raise DriveImportError("Google Drive returned an unexpected file listing.")
        for item in payload.get("files", []):
            if not isinstance(item, dict) or item.get("mimeType") not in ALLOWED_MIME:
                continue
            if not isinstance(item.get("id"), str) or not isinstance(item.get("name"), str):
                continue
            try:
                size = int(item.get("size", 0))
            except (TypeError, ValueError):
                continue
            if size < 0 or size > MAX_FILE_BYTES:
                continue
            files.append(item)
        page_token = payload.get("nextPageToken")
        if not page_token:
            return files
    raise DriveImportError("Drive listing exceeded the safe page limit; narrow the selected folder.")


def download_text(file_meta: dict, *, token: str | None = None) -> str:
    """Download and decode a supported text file or export a Google Doc/Sheet."""
    if not isinstance(file_meta, dict):
        raise ValueError("file metadata must be an object")
    file_id, mime = file_meta.get("id"), file_meta.get("mimeType")
    if not isinstance(file_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{5,200}", file_id):
        raise ValueError("invalid Google Drive file ID")
    kind = ALLOWED_MIME.get(mime)
    if kind is None:
        raise DriveImportError("Unsupported file type; only text, JSONL, CSV, Google Docs and Sheets are allowed.")
    bearer = _token(token)
    encoded_id = quote(file_id, safe="")
    if kind == "gdoc":
        url = API + "/files/" + encoded_id + "/export?" + urlencode({"mimeType": "text/plain"})
    elif kind == "sheet":
        url = API + "/files/" + encoded_id + "/export?" + urlencode({"mimeType": "text/csv"})
    else:
        url = API + "/files/" + encoded_id + "?alt=media"
    raw = _request(url, bearer)
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise DriveImportError("File is not valid UTF-8 text; it was skipped.") from exc


def stage_folder(folder_id: str, output_path: str | Path, *, token: str | None = None) -> dict:
    """Stage text as JSONL with hashes and unverified licensing; never trains automatically."""
    bearer = _token(token)
    files = list_folder(folder_id, token=bearer)
    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    seen: set[str] = set()
    staged = skipped = 0
    with target.open("w", encoding="utf-8", newline="\n") as out:
        for meta in files:
            try:
                content = download_text(meta, token=bearer)
            except DriveImportError:
                skipped += 1
                continue
            digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
            if digest in seen:
                skipped += 1
                continue
            seen.add(digest)
            row = {
                "repo": "google-drive-user-authorized",
                "path": meta["name"],
                "source_url": meta.get("webViewLink") or ("https://drive.google.com/open?id=" + meta["id"]),
                "license": "UNVERIFIED_USER_CONTENT",
                "content": content,
                "sha256": digest,
                "drive_file_id": meta["id"],
                "modified_time": meta.get("modifiedTime"),
                "training_eligible": False,
                "review_required": True,
            }
            out.write(json.dumps(row, ensure_ascii=False) + "\n")
            staged += 1
    return {"staged": staged, "skipped": skipped, "output": str(target),
            "training_started": False, "license_review_required": True}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder-id", required=True, help="Explicit Drive folder ID; no whole-Drive scan.")
    parser.add_argument("--output", default="data/eleptical_drive_staging.jsonl")
    args = parser.parse_args()
    try:
        result = stage_folder(args.folder_id, args.output)
    except (DriveImportError, ValueError) as exc:
        print("Drive import stopped: " + str(exc), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
