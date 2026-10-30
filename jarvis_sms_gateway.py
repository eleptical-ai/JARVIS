"""Read-only SMS inbox for phone numbers owned by the configured Twilio account.

No number rental, public/shared OTP pool, verification bypass, sending, or account
creation is implemented. Credentials are read only from server environment.
"""
from __future__ import annotations

import base64
import json
import os
import re
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API_ROOT = "https://api.twilio.com/2010-04-01"
MAX_RESPONSE = 1_000_000


def _config():
    sid = os.environ.get("TWILIO_ACCOUNT_SID", "").strip()
    token = os.environ.get("TWILIO_AUTH_TOKEN", "").strip()
    if not re.fullmatch(r"AC[a-fA-F0-9]{32}", sid) or not token:
        raise RuntimeError("Twilio is not configured. Set TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN on the JARVIS server.")
    return sid, token


def _get(path: str, params: dict | None = None) -> dict:
    sid, token = _config()
    if not path.startswith(f"/Accounts/{sid}/") or ".." in path:
        raise ValueError("invalid_provider_path")
    url = API_ROOT + path
    if params:
        url += "?" + urlencode(params)
    auth = base64.b64encode(f"{sid}:{token}".encode()).decode("ascii")
    request = Request(url, headers={"Authorization": "Basic " + auth, "Accept": "application/json"})
    try:
        with urlopen(request, timeout=10) as response:
            raw = response.read(MAX_RESPONSE + 1)
    except Exception as exc:
        raise RuntimeError("Twilio request failed; check server connectivity and provider credentials.") from exc
    if len(raw) > MAX_RESPONSE:
        raise RuntimeError("Twilio response exceeded the 1 MB safety limit.")
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError("Twilio returned an invalid response.") from exc
    if not isinstance(data, dict):
        raise RuntimeError("Twilio returned an unexpected response.")
    return data


def owned_numbers(_: dict | None = None) -> dict:
    sid, _ = _config()
    data = _get(f"/Accounts/{sid}/IncomingPhoneNumbers.json", {"PageSize": "50"})
    rows = data.get("incoming_phone_numbers", [])
    if not isinstance(rows, list):
        raise RuntimeError("Twilio returned an invalid number list.")
    numbers = []
    for row in rows[:50]:
        if not isinstance(row, dict):
            continue
        numbers.append({
            "phone_number": str(row.get("phone_number", ""))[:32],
            "friendly_name": str(row.get("friendly_name", ""))[:80],
            "capabilities": {k: bool((row.get("capabilities") or {}).get(k)) for k in ("sms", "mms", "voice")},
            "status": "owned_by_configured_account",
        })
    return {"provider": "Twilio", "count": len(numbers), "numbers": numbers,
            "note": "Only numbers owned by the configured Twilio account are listed."}


def inbox(args: dict) -> dict:
    phone = args.get("phone_number")
    limit = args.get("limit", 20)
    if not isinstance(phone, str) or not re.fullmatch(r"\+[1-9]\d{7,14}", phone):
        raise ValueError("phone_number must be an E.164 number such as +14155550123")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 50:
        raise ValueError("limit must be an integer from 1 to 50")
    sid, _ = _config()
    owned = _get(f"/Accounts/{sid}/IncomingPhoneNumbers.json", {"PhoneNumber": phone, "PageSize": "2"})
    rows = owned.get("incoming_phone_numbers", [])
    if not isinstance(rows, list) or not any(isinstance(x, dict) and x.get("phone_number") == phone for x in rows):
        raise ValueError("This number is not owned by the configured Twilio account.")
    data = _get(f"/Accounts/{sid}/Messages.json", {"To": phone, "PageSize": str(limit)})
    messages = data.get("messages", [])
    if not isinstance(messages, list):
        raise RuntimeError("Twilio returned an invalid message list.")
    result = []
    for item in messages[:limit]:
        if not isinstance(item, dict) or item.get("direction") not in ("inbound", "inbound-api"):
            continue
        if item.get("to") != phone:
            continue
        result.append({
            "sid": str(item.get("sid", ""))[:40],
            "from": str(item.get("from", ""))[:32],
            "to": phone,
            "body": str(item.get("body", ""))[:1000],
            "received_at": str(item.get("date_created", ""))[:64],
            "status": str(item.get("status", ""))[:24],
        })
    return {"provider": "Twilio", "phone_number": phone, "count": len(result),
            "messages": result, "read_only": True,
            "note": "Inbound messages for your account-owned number only. SMS may contain sensitive information; do not share screenshots or message contents."}
