"""Safe static file triage for JARVIS (no execution, networking, or extraction).

This module reports hashes, recognizable file formats, bounded printable strings,
and ZIP/APK contents. It is an analysis aid, not a malware verdict.
"""
from __future__ import annotations

import base64
import hashlib
import re
import zipfile
import io
from pathlib import PurePosixPath

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_STRINGS = 200
MAX_ARCHIVE_ENTRIES = 500
MAX_ARCHIVE_UNCOMPRESSED = 50 * 1024 * 1024
PRINTABLE = re.compile(rb"[\x20-\x7e]{6,}")
UTF16LE = re.compile(rb"(?:[\x20-\x7e]\x00){6,}")
INDICATORS = {
    "process_or_shell": [b"powershell", b"cmd.exe", b"/bin/sh", b"subprocess", b"os.system"],
    "injection_or_memory": [b"createremotethread", b"virtualalloc", b"writeprocessmemory", b"ptrace"],
    "persistence_or_credentials": [b"runonce", b"currentversion\\run", b"credential", b"keylog", b"stealer"],
    "networking": [b"socket", b"http://", b"https://", b"websocket"],
}


def _format(data: bytes) -> str:
    if data.startswith(b"MZ"):
        return "PE/DOS executable (MZ header; PE signature not fully validated)"
    if data.startswith(b"\x7fELF"):
        return "ELF executable or object"
    if data.startswith(b"PK\x03\x04") or data.startswith(b"PK\x05\x06") or data.startswith(b"PK\x07\x08"):
        return "ZIP-compatible archive (may be APK/JAR)"
    if data.startswith(b"\xfe\xed\xfa\xce") or data.startswith(b"\xce\xfa\xed\xfe") or data.startswith(b"\xfe\xed\xfa\xcf") or data.startswith(b"\xcf\xfa\xed\xfe") or data.startswith(b"\xca\xfe\xba\xbe"):
        return "Mach-O or universal binary"
    if data.startswith(b"%PDF-"):
        return "PDF document"
    if data.startswith(b"#!"):
        return "Script with shebang"
    if data.startswith(b"\x00asm"):
        return "WebAssembly module"
    if data.lstrip().startswith((b"{", b"[")):
        return "Possible JSON/text data"
    if not data:
        return "Empty file"
    if b"\x00" not in data[:4096]:
        return "Text or unknown binary"
    return "Unknown binary"


def analyze_file(args: dict) -> dict:
    """Analyze a caller-supplied file encoded as base64 without saving or executing it."""
    name = args.get("filename", "sample.bin")
    encoded = args.get("content_base64", "")
    if not isinstance(name, str) or not name or len(name) > 200:
        raise ValueError("filename must be a non-empty string of at most 200 characters")
    if not isinstance(encoded, str) or not encoded or len(encoded) > 7_000_000:
        raise ValueError("content_base64 must contain a file of at most 5 MiB")
    try:
        raw = base64.b64decode(encoded, validate=True)
    except Exception as exc:
        raise ValueError("invalid_base64") from exc
    if not raw or len(raw) > MAX_FILE_BYTES:
        raise ValueError("file must be between 1 byte and 5 MiB")

    lower_name = name.lower()
    result = {
        "filename": PurePosixPath(name.replace("\\", "/")).name,
        "size_bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "md5": hashlib.md5(raw, usedforsecurity=False).hexdigest(),  # Compatibility fingerprint, not a security primitive.
        "file_type": _format(raw),
        "analysis_mode": "static_only",
        "executed": False,
        "indicators": [],
        "strings": [],
        "archive": None,
        "limitations": ["Static triage only; indicators are heuristic and do not prove maliciousness."],
    }

    haystack = raw.lower()
    for category, tokens in INDICATORS.items():
        found = [token.decode("ascii", "replace") for token in tokens if token in haystack]
        if found:
            result["indicators"].append({"category": category, "matches": found[:10]})

    candidates = []
    for match in PRINTABLE.finditer(raw):
        candidates.append(match.group().decode("ascii", "replace"))
    for match in UTF16LE.finditer(raw):
        try:
            candidates.append(match.group().decode("utf-16le", "replace"))
        except Exception:
            pass
    seen = set()
    strings = []
    for value in candidates:
        value = value[:300]
        if value not in seen:
            seen.add(value)
            strings.append(value)
        if len(strings) >= MAX_STRINGS:
            break
    result["strings"] = strings

    if raw.startswith((b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")):
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                infos = archive.infolist()
                if len(infos) > MAX_ARCHIVE_ENTRIES:
                    result["limitations"].append("Archive entry count exceeds preview limit.")
                    infos = infos[:MAX_ARCHIVE_ENTRIES]
                total = sum(max(0, item.file_size) for item in infos)
                entries = []
                for item in infos[:100]:
                    path = item.filename.replace("\\", "/")
                    entries.append({
                        "name": path[:240],
                        "size_bytes": item.file_size,
                        "compressed_bytes": item.compress_size,
                        "is_directory": item.is_dir(),
                    })
                names = {item.filename for item in infos}
                result["archive"] = {
                    "entry_count_reported": len(archive.infolist()),
                    "preview": entries,
                    "android_apk_hint": "AndroidManifest.xml" in names and any(n.startswith("classes") and n.endswith(".dex") for n in names),
                    "jar_hint": "META-INF/MANIFEST.MF" in names and any(n.endswith(".class") for n in names),
                    "dex_files": [n for n in names if n.endswith(".dex")][:20],
                    "native_libraries": [n for n in names if n.endswith((".so", ".dll", ".dylib"))][:50],
                    "declared_uncompressed_bytes_previewed": total,
                    "archive_limit_bytes": MAX_ARCHIVE_UNCOMPRESSED,
                }
                if total > MAX_ARCHIVE_UNCOMPRESSED:
                    result["limitations"].append("Archive declares more than 50 MiB uncompressed; contents were not extracted.")
        except (zipfile.BadZipFile, OSError, RuntimeError):
            result["limitations"].append("ZIP signature detected but archive structure could not be parsed.")
    if lower_name.endswith(".apk") and not result["archive"]:
        result["limitations"].append("File extension is APK, but no valid ZIP/APK container was detected.")
    return result
