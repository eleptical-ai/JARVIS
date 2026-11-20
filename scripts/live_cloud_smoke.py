"""Live JARVIS cloud/API smoke check (stdlib only)."""
import json
import os
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = "https://jarvis-cloud-0s16.onrender.com"
CHAT_ATTEMPTS = 3
CHAT_RETRY_DELAYS = (3, 8)
CHAT_CONFIRMATION_ENV = "JARVIS_LIVE_CHAT_NO_CHARGE_CONFIRMED"


def fetch(path, payload=None, timeout=90):
    body = json.dumps(payload).encode() if payload is not None else None
    headers = {"Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    req = Request(BASE + path, data=body, headers=headers, method="POST" if body else "GET")
    try:
        with urlopen(req, timeout=timeout) as response:
            data = json.loads(response.read().decode())
            return response.status, data
    except HTTPError as exc:
        try:
            data = json.loads(exc.read().decode())
            detail = data.get("error") or data.get("message") or "HTTP error"
        except Exception:
            detail = "HTTP error"
        raise RuntimeError(f"{path}: HTTP {exc.code} ({detail})") from None
    except (URLError, TimeoutError, OSError) as exc:
        raise RuntimeError(f"{path}: connection failed ({getattr(exc, 'reason', exc)})") from None


def fetch_chat_with_retry(payload):
    """Retry transient upstream/provider failures without masking persistent errors."""
    for attempt in range(CHAT_ATTEMPTS):
        try:
            return fetch("/api/public-chat", payload, timeout=120)
        except RuntimeError as exc:
            transient = any(code in str(exc) for code in (
                "HTTP 502", "HTTP 503", "HTTP 504",
                "AI_PROVIDER_HTTP_502", "AI_PROVIDER_HTTP_503", "AI_PROVIDER_HTTP_504",
            ))
            if not transient or attempt == CHAT_ATTEMPTS - 1:
                raise
            delay = CHAT_RETRY_DELAYS[min(attempt, len(CHAT_RETRY_DELAYS) - 1)]
            print(f"Transient AI provider error; retrying chat ({attempt + 2}/{CHAT_ATTEMPTS}) in {delay}s.")
            time.sleep(delay)


def main():
    try:
        status, health = fetch("/api/health")
        if status != 200 or health.get("service") != "JARVIS Cloud Gateway" or health.get("core") != "online":
            raise RuntimeError("health endpoint did not report the JARVIS core online")
        print(f"PASS health: HTTP {status}; model={health.get('model', 'unknown')}")

        # A real hosted-model request may consume quota or incur charges. Keep
        # scheduled checks health-only unless an operator explicitly confirms
        # the selected provider/model is no-charge and quota is available.
        if os.getenv(CHAT_CONFIRMATION_ENV, "").strip().lower() not in ("1", "true", "yes", "on"):
            print(
                "SKIP AI chat: GitHub Actions runs remain health-only. For a separate local "
                f"operator run, set {CHAT_CONFIRMATION_ENV}=true in the process environment "
                "only after independently verifying the exact provider, account, model, quota, "
                "and billing terms are no-charge."
            )
            print("PASS: health-only smoke verified; live AI inference was not tested.")
            return 0

        if not health.get("public_chat_enabled"):
            raise RuntimeError("public chat is disabled")
        if not health.get("ai_configured"):
            raise RuntimeError("AI_API_KEY is not configured")
        status, chat = fetch_chat_with_retry({
            "message": "In one short sentence, confirm that the JARVIS live chat check is working."
        })
        answer = chat.get("answer") or chat.get("message")
        if status != 200 or chat.get("status") == "degraded" or not isinstance(answer, str) or not answer.strip():
            raise RuntimeError("public AI chat returned no usable answer")
        print(f"PASS AI chat: HTTP {status}; status={chat.get('status', 'unspecified')}; answer_chars={len(answer.strip())}")
        print("PASS: live health and AI chat are verified.")
        return 0
    except RuntimeError as exc:
        print(f"FAIL live JARVIS smoke check: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
