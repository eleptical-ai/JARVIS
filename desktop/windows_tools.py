"""Local-only Windows tools for JARVIS desktop.

Actions are allow-listed and require explicit confirmation. This module is never
imported by the cloud gateway. Optional OCR/Office dependencies fail closed.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import webbrowser
from pathlib import Path
from urllib.parse import urlparse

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


def launch_app(alias: str, *, confirmed: bool = False) -> dict:
    """Launch a fixed Windows app alias; no free-form command execution."""
    key = str(alias).strip().lower()
    if key not in APP_ALIASES:
        raise ValueError("App is not in the JARVIS allow-list.")
    if not confirmed:
        return {"status": "approval_required", "action": "launch_app", "app": key}
    if os.name != "nt":
        raise RuntimeError("Windows app launching is available only on Windows.")
    subprocess.Popen(APP_ALIASES[key], shell=False, close_fds=True)
    return {"status": "completed", "app": key}


def keyboard_shortcut(shortcut: str, *, confirmed: bool = False) -> dict:
    """Send a small allow-list of common keyboard shortcuts after explicit confirmation."""
    if os.name != "nt":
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
        raise ValueError("Supported shortcuts: " + ", ".join(allowed))
    if not confirmed:
        return {"status": "approval_required", "action": "keyboard_shortcut", "shortcut": key}
    try:
        import pyautogui
    except ImportError as exc:
        raise RuntimeError("Install pyautogui to enable keyboard automation.") from exc
    pyautogui.FAILSAFE = True
    pyautogui.hotkey(*allowed[key], interval=0.08)
    return {"status": "completed", "shortcut": key}


def open_website(url: str, *, confirmed: bool = False) -> dict:
    """Open only HTTPS pages on a small allow-list; reject arbitrary destinations."""
    parsed = urlparse(str(url).strip())
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or host not in ALLOWED_WEB_HOSTS or parsed.username or parsed.password:
        raise ValueError("Only allow-listed HTTPS websites are supported.")
    if not confirmed:
        return {"status": "approval_required", "action": "open_website", "url": parsed.geturl()}
    opened = webbrowser.open(parsed.geturl(), new=2)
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


def update_excel_cell(path: str, sheet_name: str, cell: str, value: str, *, confirmed: bool = False) -> dict:
    """Update one XLSX cell only after confirmation, preserving a timestamped backup."""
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
        if not confirmed:
            return {"status": "approval_required", "filename": file_path.name,
                    "sheet": sheet_name, "cell": str(cell).upper(),
                    "old_value": str(old_value)[:300], "new_value": new_value[:300]}
        backup = file_path.with_name(file_path.stem + ".jarvis-backup-" +
                                     datetime.now().strftime("%Y%m%d-%H%M%S-%f") + file_path.suffix)
        shutil.copy2(file_path, backup)
        sheet[str(cell).upper()] = new_value
        book.save(file_path)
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
        {"name": "launch_app", "description": "Open an allow-listed Windows app after confirmation",
         "inputs": ["notepad", "calculator", "paint", "file explorer", "task manager"]},
        {"name": "keyboard_shortcut", "description": "Send an allow-listed keyboard shortcut after confirmation",
         "shortcuts": ["ctrl+s", "ctrl+c", "ctrl+v", "ctrl+x", "ctrl+z", "ctrl+y", "ctrl+a", "ctrl+f", "alt+tab", "win+e"]},
        {"name": "open_website", "description": "Open allow-listed HTTPS sites after confirmation",
         "hosts": sorted(ALLOWED_WEB_HOSTS)},
        {"name": "inspect_office_file", "description": "Read-only preview for local Excel, Word, CSV, TXT, and Markdown files"},
        {"name": "update_excel_cell", "description": "Update one XLSX cell after explicit approval and create a backup first"},
        {"name": "ocr_image", "description": "Read text from local images using optional Tesseract OCR"},
    ]
