"""Safe local diagnostics for JARVIS installations.

This module only checks Python/runtime metadata, expected project files, and
whether selected optional Python packages are importable. It never reads
environment variable values, API keys, tokens, chat history, or user documents.
It performs no network requests and makes no changes to the machine.
"""
from __future__ import annotations

import importlib.util
import json
import platform
from pathlib import Path
import sys

REQUIRED_FILES = (
    "jarvis_agent_core_v3.py",
    "jarvis_tool_registry.py",
    "jarvis_cloud.py",
    "jarvis_self_improvement.py",
    "desktop/jarvis_desktop.py",
    "desktop/windows_tools.py",
)
OPTIONAL_MODULES = {
    "openpyxl": "Excel file support",
    "docx": "Word document support",
    "PIL": "Image handling",
    "pytesseract": "OCR Python wrapper (Tesseract engine is separate)",
    "pyautogui": "Desktop keyboard/mouse automation",
}


def collect_diagnostics(root=None) -> dict:
    """Return a JSON-serializable report without reading secrets or user data."""
    project_root = Path(root).expanduser().resolve() if root is not None else Path(__file__).resolve().parent
    files = {
        relative: (project_root / relative).is_file()
        for relative in REQUIRED_FILES
    }
    optional = {
        name: {
            "available": importlib.util.find_spec(name) is not None,
            "purpose": purpose,
        }
        for name, purpose in OPTIONAL_MODULES.items()
    }
    supported_python = sys.version_info >= (3, 10)
    issues = []
    if not supported_python:
        issues.append("Python 3.10 or newer is recommended.")
    missing_files = [name for name, exists in files.items() if not exists]
    if missing_files:
        issues.append("Missing project files: " + ", ".join(missing_files))
    if not optional["openpyxl"]["available"]:
        issues.append("Optional dependency missing: openpyxl (Excel file support).")
    if not optional["docx"]["available"]:
        issues.append("Optional dependency missing: python-docx (Word document support).")
    return {
        "status": "ok" if not issues else "attention_needed",
        "python": {
            "version": platform.python_version(),
            "implementation": platform.python_implementation(),
            "supported": supported_python,
        },
        "platform": platform.system(),
        "project_root": str(project_root),
        "required_files": files,
        "optional_dependencies": optional,
        "issues": issues,
        "privacy": {
            "network_requests": False,
            "reads_secret_values": False,
            "reads_chat_history_or_user_documents": False,
            "changes_files_or_settings": False,
        },
    }


def main() -> int:
    report = collect_diagnostics()
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["status"] == "ok" else 1


if __name__ == "__main__":
    raise SystemExit(main())
