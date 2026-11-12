"""Read-only, zero-wake client for an explicitly configured Freefield server.

This adapter deliberately exposes catalog and status only. It never wakes a GPU,
submits a workflow, downloads model weights, or changes Freefield state.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from urllib.parse import urlsplit

MAX_CATALOG_BYTES = 2_000_000
MAX_STATUS_BYTES = 256_000
TIMEOUT_SECONDS = 5


def _configuration() -> tuple[str, str]:
    raw = os.environ.get("JARVIS_FREEFIELD_BASE_URL", "").strip().rstrip("/")
    token = os.environ.get("JARVIS_FREEFIELD_TOKEN", "").strip()
    if not raw:
        raise RuntimeError("freefield_not_configured")
    parsed = urlsplit(raw)
    local = parsed.hostname in {"localhost", "127.0.0.1", "::1"}
    if (parsed.scheme != "https" and not (parsed.scheme == "http" and local)):
        raise ValueError("Freefield must use HTTPS; HTTP is allowed only for loopback")
    if not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("invalid Freefield base URL")
    if parsed.path not in ("", "/"):
        raise ValueError("Freefield base URL must not include a path")
    if not token:
        raise RuntimeError("freefield_token_not_configured")
    return raw, token


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _get(path: str, maximum: int) -> dict:
    base, token = _configuration()
    request = urllib.request.Request(
        base + path,
        headers={"Authorization": "Bearer " + token, "Accept": "application/json",
                 "User-Agent": "JARVIS-Freefield-Adapter/1.0"},
        method="GET",
    )
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(request, timeout=TIMEOUT_SECONDS) as response:
            if response.status != 200:
                raise RuntimeError("freefield_http_" + str(response.status))
            raw = response.read(maximum + 1)
    except urllib.error.HTTPError as exc:
        raise RuntimeError("freefield_http_" + str(exc.code)) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise RuntimeError("freefield_unavailable") from exc
    if len(raw) > maximum:
        raise RuntimeError("freefield_response_too_large")
    try:
        value = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError("freefield_invalid_json") from exc
    if not isinstance(value, dict):
        raise RuntimeError("freefield_invalid_response")
    return value


def catalog(_: dict | None = None) -> dict:
    """Return the app catalog without waking a GPU or submitting work."""
    payload = _get("/api/apps", MAX_CATALOG_BYTES)
    rows = payload.get("apps", payload.get("items", []))
    if not isinstance(rows, list):
        raise RuntimeError("freefield_catalog_shape_invalid")
    apps = []
    for row in rows[:200]:
        if not isinstance(row, dict):
            continue
        apps.append({
            "id": str(row.get("id", ""))[:100],
            "name": str(row.get("name", ""))[:160],
            "section": str(row.get("section", ""))[:40],
            "summary": str(row.get("summary", ""))[:500],
            "status": str(row.get("status", ""))[:40],
            "runnable": bool(row.get("runnable", False)),
            "vram": row.get("vram") if isinstance(row.get("vram"), dict) else None,
            "models": row.get("models", [])[:30] if isinstance(row.get("models"), list) else [],
        })
    return {"provider": "Freefield", "count": len(apps), "apps": apps,
            "execution_enabled": False,
            "note": "Read-only catalog. This request does not wake a GPU or run an app."}


def status(_: dict | None = None) -> dict:
    """Read Freefield's passive status endpoint; this endpoint never wakes its GPU."""
    payload = _get("/api/gpu", MAX_STATUS_BYTES)
    return {"provider": "Freefield", "status": payload, "execution_enabled": False,
            "note": "Passive status only; no GPU wake, model download, or workflow execution."}
