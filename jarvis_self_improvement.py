"""Local, bounded feedback journal for JARVIS self-improvement.

This module records explicit user feedback and turns repeated themes into review
suggestions. It never edits code, executes commands, or sends feedback to a server.
"""
from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
import tempfile

CATEGORIES = ("accuracy", "usability", "speed", "voice", "tools", "other")
MAX_ENTRIES = 200
MAX_FEEDBACK_LENGTH = 2000


def _journal_path(path=None) -> Path:
    if path:
        return Path(path)
    configured = os.environ.get("JARVIS_IMPROVEMENT_FILE")
    if configured:
        return Path(configured)
    return Path.home() / ".jarvis" / "self_improvement.json"


def _read(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("entries", []), list):
            entries = [item for item in data.get("entries", []) if isinstance(item, dict)]
            return {"version": 1, "entries": entries[-MAX_ENTRIES:]}
    except (OSError, json.JSONDecodeError, UnicodeError):
        pass
    return {"version": 1, "entries": []}


def _write_atomic(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix="jarvis-improve-", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp_name, path)
    finally:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass


def record_feedback(feedback: str, category: str = "other", path=None) -> dict:
    if not isinstance(feedback, str):
        raise ValueError("feedback must be text")
    feedback = feedback.strip()
    if not feedback or len(feedback) > MAX_FEEDBACK_LENGTH:
        raise ValueError(f"feedback must contain 1-{MAX_FEEDBACK_LENGTH} characters")
    category = str(category or "other").strip().lower()
    if category not in CATEGORIES:
        raise ValueError("unsupported feedback category")
    journal_path = _journal_path(path)
    journal = _read(journal_path)
    entry = {
        "created_at": dt.datetime.now().astimezone().isoformat(),
        "category": category,
        "feedback": feedback,
    }
    journal["entries"] = (journal["entries"] + [entry])[-MAX_ENTRIES:]
    _write_atomic(journal_path, journal)
    return {"status": "saved", "count": len(journal["entries"]), "entry": entry}


def build_review(path=None) -> dict:
    """Return deterministic suggestions based on feedback; make no changes."""
    entries = _read(_journal_path(path))["entries"]
    counts = {category: 0 for category in CATEGORIES}
    for entry in entries:
        category = entry.get("category", "other")
        if category in counts:
            counts[category] += 1
    suggestions = []
    guidance = {
        "accuracy": "Add regression examples for incorrect answers and verify them before release.",
        "usability": "Simplify the most frequently reported confusing workflow.",
        "speed": "Measure response latency before changing models or network settings.",
        "voice": "Add repeatable microphone and speech-recognition checks before changing voice settings.",
        "tools": "Improve the relevant allow-listed tool and add a test; keep approval gates enabled.",
        "other": "Group feedback into a clearer category and turn one repeated issue into a test.",
    }
    for category in CATEGORIES:
        if counts[category]:
            suggestions.append({
                "category": category,
                "feedback_count": counts[category],
                "suggestion": guidance[category],
            })
    return {
        "status": "review_ready",
        "cycle": len(entries),
        "total_feedback": len(entries),
        "category_counts": counts,
        "suggestions": suggestions,
        "automatic_code_changes": False,
        "remote_upload": False,
    }
