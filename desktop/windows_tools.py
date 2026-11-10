"""Local-only Windows tools for JARVIS desktop.

Actions are allow-listed. Anything that changes state needs a two-step flow:

  1. call the tool WITHOUT an approval token -> it returns a preview plus a one-time `approval_token`;
  2. show the preview to the user; if they agree, call the same tool again with the SAME arguments
     and `approval_token=...`.

A token is bound to the exact arguments it was issued for, is single-use, expires after
APPROVAL_TTL_SECONDS, and is burned by any mismatched attempt. For Excel edits it is also bound to the
file's size and modification time, so a workbook that changed after the preview cannot be edited under
an old approval. Every preview, approval, denial, execution and failure is appended to a JSONL audit log
(`JARVIS_AUDIT_FILE`, default ~/.jarvis/audit.jsonl); the log stores sizes/hashes, never cell values.
This module is never imported by the cloud gateway. Optional OCR/Office dependencies fail closed.
"""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import shutil
import subprocess
import sys
import threading
import time
import webbrowser
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

APPROVAL_TTL_SECONDS = 120
MAX_PENDING_APPROVALS = 50
AUDIT_MAX_BYTES = 1_000_000
_approvals: dict[str, tuple[str, float]] = {}
_approval_lock = threading.Lock()


class ApprovalError(PermissionError):
    """The approval token is missing, unknown/used, expired, or does not match this exact action."""

    def __init__(self, reason: str):
        super().__init__("Approval rejected: " + reason)
        self.reason = reason


def _is_windows() -> bool:
    return os.name == "nt"


def audit_path() -> Path:
    return Path(os.getenv("JARVIS_AUDIT_FILE") or (Path.home() / ".jarvis" / "audit.jsonl"))


def audit(event: str, action: str, **fields) -> None:
    """Append one JSON line. Auditing must never break a tool, so failures are swallowed."""
    try:
        path = audit_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists() and path.stat().st_size > AUDIT_MAX_BYTES:
            path.replace(path.with_name(path.name + ".1"))  # one rotated generation, bounded disk use
        record = {"ts": datetime.now().astimezone().isoformat(), "event": event, "action": action, **fields}
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError:
        pass


def _fingerprint(action: str, params: dict) -> str:
    return hashlib.sha256(json.dumps([action, params], sort_keys=True, default=str).encode("utf-8")).hexdigest()


def issue_approval(action: str, params: dict) -> str:
    now = time.monotonic()
    token = secrets.token_urlsafe(18)
    with _approval_lock:
        for key in [k for k, (_, exp) in _approvals.items() if exp <= now]:
            del _approvals[key]
        while len(_approvals) >= MAX_PENDING_APPROVALS:  # bounded: drop the oldest pending approval
            del _approvals[next(iter(_approvals))]
        _approvals[token] = (_fingerprint(action, params), now + APPROVAL_TTL_SECONDS)
    audit("preview", action, params_hash=_fingerprint(action, params)[:16])
    return token


def consume_approval(action: str, params: dict, token: str | None) -> None:
    """Validate and burn a token. Any failure raises ApprovalError and is audited."""
    reason = None
    if not token or not isinstance(token, str):
        reason = "missing_token"
    else:
        with _approval_lock:
            entry = _approvals.pop(token, None)  # popped first: single use, and a wrong attempt burns it
        if entry is None:
            reason = "unknown_or_already_used"
        elif entry[1] <= time.monotonic():
            reason = "expired"
        elif entry[0] != _fingerprint(action, params):
            reason = "arguments_changed_since_preview"
    if reason:
        audit("denied", action, reason=reason)
        raise ApprovalError(reason)
    audit("approved", action, params_hash=_fingerprint(action, params)[:16])

APP_ALIASES = {
    "notepad": ["notepad.exe"],
    "calculator": ["calc.exe"],
    "paint": ["mspaint.exe"],
    "file explorer": ["explorer.exe"],
    "task manager": ["taskmgr.exe"],
}
ALLOWED_WEB_HOSTS = {
    "google.com", "www.google.com", "wikipedia.org", "www.wikipedia.org",
    "github.com", "www.github.com", "support.microsoft.com", "www.microsoft.com",
}
OFFICE_EXTENSIONS = {".xlsx", ".xlsm", ".csv", ".docx", ".txt", ".md"}
OCR_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"}


def launch_app(alias: str, *, approval_token: str | None = None) -> dict:
    """Launch a fixed Windows app alias; no free-form command execution."""
    key = str(alias).strip().lower()
    if key not in APP_ALIASES:
        audit("denied", "launch_app", reason="app_not_allowlisted")
        raise ValueError("App is not in the JARVIS allow-list.")
    params = {"app": key}
    if approval_token is None:
        return {"status": "approval_required", "action": "launch_app", "app": key,
                "approval_token": issue_approval("launch_app", params), "expires_in": APPROVAL_TTL_SECONDS}
    consume_approval("launch_app", params, approval_token)
    if not _is_windows():
        audit("skipped", "launch_app", reason="unsupported_platform")
        raise RuntimeError("Windows app launching is available only on Windows.")
    try:
        subprocess.Popen(APP_ALIASES[key], shell=False, close_fds=True)
    except OSError as exc:
        audit("failed", "launch_app", error=type(exc).__name__)
        raise
    audit("executed", "launch_app", app=key)
    return {"status": "completed", "app": key}


def keyboard_shortcut(shortcut: str, *, approval_token: str | None = None) -> dict:
    """Send a small allow-list of common keyboard shortcuts after explicit confirmation."""
    if not _is_windows():
        raise RuntimeError("Keyboard automation is available only on Windows.")
    allowed = {
        "ctrl+s": ("ctrl", "s"), "ctrl+c": ("ctrl", "c"),
        "ctrl+v": ("ctrl", "v"), "ctrl+x": ("ctrl", "x"),
        "ctrl+z": ("ctrl", "z"), "ctrl+y": ("ctrl", "y"),
        "ctrl+a": ("ctrl", "a"), "ctrl+f": ("ctrl", "f"),
        "alt+tab": ("alt", "tab"), "win+e": ("win", "e"),
    }
    key = str(shortcut).strip().lower().replace(" ", "")
    if key not in allowed:
        audit("denied", "keyboard_shortcut", reason="shortcut_not_allowlisted")
        raise ValueError("Supported shortcuts: " + ", ".join(allowed))
    params = {"shortcut": key}
    if approval_token is None:
        return {"status": "approval_required", "action": "keyboard_shortcut", "shortcut": key,
                "approval_token": issue_approval("keyboard_shortcut", params), "expires_in": APPROVAL_TTL_SECONDS}
    consume_approval("keyboard_shortcut", params, approval_token)
    try:
        import pyautogui
    except ImportError as exc:
        audit("failed", "keyboard_shortcut", error="pyautogui_missing")
        raise RuntimeError("Install pyautogui to enable keyboard automation.") from exc
    pyautogui.FAILSAFE = True
    pyautogui.hotkey(*allowed[key], interval=0.08)
    audit("executed", "keyboard_shortcut", shortcut=key)
    return {"status": "completed", "shortcut": key}


def open_website(url: str, *, approval_token: str | None = None) -> dict:
    """Open only HTTPS pages on a small allow-list; reject arbitrary destinations."""
    parsed = urlparse(str(url).strip())
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or host not in ALLOWED_WEB_HOSTS or parsed.username or parsed.password:
        audit("denied", "open_website", reason="url_not_allowlisted", host=host[:100])
        raise ValueError("Only allow-listed HTTPS websites are supported.")
    params = {"url": parsed.geturl()}
    if approval_token is None:
        return {"status": "approval_required", "action": "open_website", "url": parsed.geturl(),
                "approval_token": issue_approval("open_website", params), "expires_in": APPROVAL_TTL_SECONDS}
    consume_approval("open_website", params, approval_token)
    opened = webbrowser.open(parsed.geturl(), new=2)
    audit("executed" if opened else "failed", "open_website", host=host)
    return {"status": "completed" if opened else "not_opened", "url": parsed.geturl()}


def inspect_office_file(path: str) -> dict:
    """Read a local spreadsheet/document and return a bounded preview; never edits files."""
    file_path = Path(path).expanduser().resolve()
    if not file_path.is_file() or file_path.suffix.lower() not in OFFICE_EXTENSIONS:
        raise ValueError("Choose an existing XLSX, XLSM, CSV, DOCX, TXT, or MD file.")
    if file_path.stat().st_size > 10 * 1024 * 1024:
        raise ValueError("Files above 10 MB are not supported.")
    ext = file_path.suffix.lower()
    if ext in {".txt", ".md"}:
        text = file_path.read_text(encoding="utf-8", errors="replace")[:12000]
        return {"status": "completed", "filename": file_path.name, "format": ext[1:],
                "preview": text, "characters": len(text)}
    if ext == ".csv":
        import csv
        with file_path.open("r", encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.reader(handle))[:21]
        return {"status": "completed", "filename": file_path.name, "format": "csv",
                "rows_preview": rows, "preview_rows": len(rows)}
    if ext in {".xlsx", ".xlsm"}:
        try:
            import openpyxl
        except ImportError as exc:
            raise RuntimeError("Spreadsheet support missing. Install openpyxl to enable it.") from exc
        book = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
        try:
            sheets = []
            for sheet in book.worksheets[:10]:
                rows = [[cell for cell in row] for row in sheet.iter_rows(min_row=1, max_row=20,
                                                                          min_col=1, max_col=12,
                                                                          values_only=True)]
                sheets.append({"name": sheet.title, "preview": rows})
            return {"status": "completed", "filename": file_path.name, "format": "excel",
                    "sheet_count": len(book.sheetnames), "sheets": sheets}
        finally:
            book.close()
    try:
        from docx import Document
    except ImportError as exc:
        raise RuntimeError("Word support missing. Install python-docx to enable it.") from exc
    document = Document(file_path)
    paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
    tables = []
    for table in document.tables[:5]:
        tables.append([[cell.text[:500] for cell in row.cells[:12]] for row in table.rows[:20]])
    preview = "\\n".join(paragraphs)[:12000]
    return {"status": "completed", "filename": file_path.name, "format": "docx",
            "preview": preview, "tables_preview": tables}


def update_excel_cell(path: str, sheet_name: str, cell: str, value: str, *, approval_token: str | None = None) -> dict:
    """Update one XLSX cell only with a valid approval token, preserving a timestamped backup."""
    import re
    import shutil
    from datetime import datetime

    file_path = Path(path).expanduser().resolve()
    if file_path.suffix.lower() != ".xlsx" or not file_path.is_file():
        raise ValueError("Only existing .xlsx files can be edited. Macro-enabled .xlsm is read-only.")
    if file_path.stat().st_size > 10 * 1024 * 1024:
        raise ValueError("Files above 10 MB are not supported.")
    if not re.fullmatch(r"[A-Za-z]{1,3}[1-9][0-9]{0,6}", str(cell).strip()):
        raise ValueError("Cell address must look like A1 or BC123.")
    if len(str(value)) > 4000:
        raise ValueError("Cell text is limited to 4000 characters.")
    try:
        import openpyxl
    except ImportError as exc:
        raise RuntimeError("Excel support missing. Install openpyxl.") from exc
    book = openpyxl.load_workbook(file_path)
    try:
        if sheet_name not in book.sheetnames:
            raise ValueError("Sheet not found. Available: " + ", ".join(book.sheetnames[:30]))
        sheet = book[sheet_name]
        old_value = sheet[str(cell).upper()].value
        # Treat user input as literal text, not an executable spreadsheet formula.
        new_value = str(value)
        if new_value.startswith(("=", "+", "-", "@")):
            new_value = "'" + new_value
        stat = file_path.stat()
        params = {"path": str(file_path), "sheet": sheet_name, "cell": str(cell).upper(),
                  "new_value": new_value, "file_size": stat.st_size, "file_mtime_ns": stat.st_mtime_ns}
        if approval_token is None:
            return {"status": "approval_required", "filename": file_path.name,
                    "sheet": sheet_name, "cell": str(cell).upper(),
                    "old_value": str(old_value)[:300], "new_value": new_value[:300],
                    "approval_token": issue_approval("update_excel_cell", params), "expires_in": APPROVAL_TTL_SECONDS}
        consume_approval("update_excel_cell", params, approval_token)
        backup = file_path.with_name(file_path.stem + ".jarvis-backup-" +
                                     datetime.now().strftime("%Y%m%d-%H%M%S-%f") + file_path.suffix)
        shutil.copy2(file_path, backup)
        sheet[str(cell).upper()] = new_value
        book.save(file_path)
        audit("executed", "update_excel_cell", file=file_path.name, sheet=sheet_name, cell=str(cell).upper(),
              new_value_chars=len(new_value), backup=backup.name)
        return {"status": "completed", "filename": file_path.name, "sheet": sheet_name,
                "cell": str(cell).upper(), "old_value": str(old_value)[:300],
                "new_value": new_value[:300], "backup": str(backup)}
    finally:
        book.close()


def ocr_image(path: str, language: str = "eng") -> dict:
    """OCR local image with optional Tesseract installation; read-only."""
    file_path = Path(path).expanduser().resolve()
    if not file_path.is_file() or file_path.suffix.lower() not in OCR_EXTENSIONS:
        raise ValueError("Choose an image file: PNG, JPG, BMP, TIF, or TIFF.")
    if file_path.stat().st_size > 12 * 1024 * 1024:
        raise ValueError("Image is larger than 12 MB.")
    if language not in {"eng", "hin", "eng+hin"}:
        raise ValueError("OCR language must be eng, hin, or eng+hin.")
    try:
        from PIL import Image
        import pytesseract
    except ImportError as exc:
        raise RuntimeError("OCR packages missing. Install Pillow and pytesseract.") from exc
    tesseract_cmd = str(getattr(pytesseract.pytesseract, "tesseract_cmd", "tesseract"))
    if not Path(tesseract_cmd).is_file() and not shutil.which(tesseract_cmd):
        raise RuntimeError("Tesseract OCR engine is not installed or not on PATH.")
    with Image.open(file_path) as image:
        text = pytesseract.image_to_string(image, lang=language, timeout=20)
    return {"status": "completed", "filename": file_path.name, "language": language, "characters": len(text),
            "text": text[:20000], "truncated": len(text) > 20000}


def tool_catalog() -> list[dict]:
    return [
        {"name": "launch_app", "description": "Open an allow-listed Windows app after approval",
         "inputs": ["notepad", "calculator", "paint", "file explorer", "task manager"]},
        {"name": "keyboard_shortcut", "description": "Send an allow-listed keyboard shortcut after approval",
         "shortcuts": ["ctrl+s", "ctrl+c", "ctrl+v", "ctrl+x", "ctrl+z", "ctrl+y", "ctrl+a", "ctrl+f", "alt+tab", "win+e"]},
        {"name": "open_website", "description": "Open allow-listed HTTPS sites after approval",
         "hosts": sorted(ALLOWED_WEB_HOSTS)},
        {"name": "inspect_office_file", "description": "Read-only preview for local Excel, Word, CSV, TXT, and Markdown files"},
        {"name": "update_excel_cell", "description": "Update one XLSX cell after explicit approval and create a backup first"},
        {"name": "ocr_image", "description": "Read text from local images using optional Tesseract OCR"},
    ]
