#!/usr/bin/env python3
"""Create a sideload-ready Excel manifest from the template.

    python scripts/make_excel_manifest.py https://jarvis-cloud-0s16.onrender.com > manifest.deploy.xml

Replaces the YOUR-JARVIS-SERVICE placeholders with your real HTTPS origin and refuses anything else.
"""
import sys
from pathlib import Path
from urllib.parse import urlparse

TEMPLATE = Path(__file__).resolve().parents[1] / "excel-addin" / "manifest.xml"
PLACEHOLDER = "https://YOUR-JARVIS-SERVICE.onrender.com"


def build(origin: str) -> str:
    parsed = urlparse(origin.strip())
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password \
            or parsed.path not in ("", "/") or parsed.query or parsed.fragment:
        raise ValueError("Give a bare HTTPS origin such as https://my-service.onrender.com")
    clean = f"https://{parsed.hostname}" + (f":{parsed.port}" if parsed.port else "")
    text = TEMPLATE.read_text(encoding="utf-8")
    if PLACEHOLDER not in text:
        raise RuntimeError("Template no longer contains the expected placeholder.")
    return text.replace(PLACEHOLDER, clean)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    try:
        sys.stdout.write(build(sys.argv[1]))
    except ValueError as exc:
        raise SystemExit(str(exc))
