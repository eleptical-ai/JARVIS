"""Live JARVIS cloud/API smoke check (stdlib only)."""
import json
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE = "https://jarvis-cloud-0s16.onrender.com"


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


def main():
    try:
        status, health = fetch("/api/health")
        if status != 200 or health.get("service") != "JARVIS Cloud Gateway" or health.get("core") != "online":
            raise RuntimeError("health endpoint did not report the JARVIS core online")
        if not health.get("public_chat_enabled"):
            raise RuntimeError("public chat is disabled")
        if not health.get("ai_configured"):
            raise RuntimeError("AI_API_KEY is not configured")
        print(f"PASS health: HTTP {status}; model={health.get('model', 'unknown')}")
        status, chat = fetch("/api/public-chat", {
            "message": "In one short sentence, confirm that the JARVIS live chat check is working."
        }, timeout=120)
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
