"""Planet high-resolution satellite tasking adapter.

Submitting an order can consume paid contract quota. The caller must first
obtain a quote and pass explicit confirm_cost=True after user approval.
"""
from __future__ import annotations

import json
import math
import os
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BASE_URL = "https://api.planet.com/tasking/v2"
MAX_RESPONSE_BYTES = 1_000_000
_UUID = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[1-8][0-9a-fA-F]{3}-[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}$")


def _api_key() -> str:
    key = os.environ.get("PL_API_KEY", "").strip()
    if not key:
        raise RuntimeError("planet_tasking_not_configured: set PL_API_KEY in the server secret manager")
    if len(key) > 512 or any(ch in key for ch in "\r\n"):
        raise RuntimeError("planet_api_key_invalid")
    return key


def _geometry(args: dict) -> dict:
    geometry = args.get("geometry")
    if not isinstance(geometry, dict):
        raise ValueError("geometry must be a GeoJSON Point or Polygon")
    kind = geometry.get("type")
    coords = geometry.get("coordinates")
    def point(p):
        return (isinstance(p, (list, tuple)) and len(p) == 2
                and all(not isinstance(v, bool) and isinstance(v, (int, float)) and math.isfinite(v) for v in p)
                and -180 <= p[0] <= 180 and -90 <= p[1] <= 90)
    if kind == "Point":
        if not point(coords):
            raise ValueError("Point coordinates must be [longitude, latitude] within valid ranges")
        return {"type": "Point", "coordinates": [float(coords[0]), float(coords[1])]}
    if kind == "Polygon":
        if not isinstance(coords, list) or len(coords) != 1:
            raise ValueError("only a single-ring Polygon is supported")
        ring = coords[0]
        if not isinstance(ring, list) or not 4 <= len(ring) <= 101 or not all(point(p) for p in ring):
            raise ValueError("Polygon ring must contain 4-101 valid coordinate pairs")
        normalized = [[float(p[0]), float(p[1])] for p in ring]
        if normalized[0] != normalized[-1]:
            raise ValueError("Polygon ring must be closed")
        if len(set(tuple(p) for p in normalized[:-1])) < 3:
            raise ValueError("Polygon must have at least 3 distinct vertices")
        return {"type": "Polygon", "coordinates": [normalized]}
    raise ValueError("geometry type must be Point or Polygon")


def _request(method: str, path: str, payload: dict | None = None) -> dict:
    key = _api_key()
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = Request(
        BASE_URL + path, data=body, method=method,
        headers={"Authorization": "api-key " + key, "Accept": "application/json",
                 "Content-Type": "application/json", "User-Agent": "JARVIS-Planet-Tasking/1.0"},
    )
    try:
        with urlopen(request, timeout=20) as response:
            raw = response.read(MAX_RESPONSE_BYTES + 1)
        if len(raw) > MAX_RESPONSE_BYTES:
            raise RuntimeError("planet_response_too_large")
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, dict):
            raise RuntimeError("planet_invalid_response")
        return data
    except HTTPError as exc:
        if exc.code in (401, 403):
            raise RuntimeError("planet_tasking_authorization_or_contract_not_enabled") from exc
        if exc.code == 429:
            raise RuntimeError("planet_tasking_rate_limited") from exc
        raise RuntimeError(f"planet_tasking_http_{exc.code}") from exc
    except (URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        raise RuntimeError("planet_tasking_unavailable") from exc


def quote(args: dict) -> dict:
    if not isinstance(args, dict):
        raise ValueError("arguments must be an object")
    geometry = _geometry(args)
    result = _request("POST", "/pricing/", {"geometry": geometry})
    return {"provider": "Planet Tasking API", "status": "quote_received",
            "pricing": result, "order_submitted": False,
            "note": "Review the returned estimate and contract/quota terms before submitting."}


def submit(args: dict) -> dict:
    if not isinstance(args, dict):
        raise ValueError("arguments must be an object")
    if args.get("confirm_cost") is not True:
        raise PermissionError("explicit_user_cost_approval_required: obtain a quote and user approval before tasking")
    geometry = _geometry(args)
    name = args.get("name", "JARVIS on-demand satellite capture")
    if not isinstance(name, str) or not name.strip() or len(name) > 120:
        raise ValueError("name must contain 1-120 characters")
    payload = {"name": name.strip(), "geometry": geometry}
    product = args.get("product")
    if product is not None:
        if product != "one_time_tasking":
            raise ValueError("product must be one_time_tasking when supplied")
        payload["product"] = product
    result = _request("POST", "/orders/", payload)
    return {"provider": "Planet Tasking API", "status": result.get("status", "submitted"),
            "order_id": result.get("id"), "order": result,
            "note": "Order submitted; capture time and delivery depend on satellite scheduling, weather, contract and processing."}


def status(args: dict) -> dict:
    order_id = args.get("order_id") if isinstance(args, dict) else None
    if not isinstance(order_id, str) or not _UUID.fullmatch(order_id):
        raise ValueError("order_id must be a valid UUID returned by Planet")
    order = _request("GET", "/orders/" + order_id + "/")
    captures = _request("GET", "/captures/?order_id=" + order_id)
    return {"provider": "Planet Tasking API", "order": order,
            "captures": captures.get("results", [])[:20],
            "note": "PUBLISHED captures indicate imagery delivery is available according to your contract."}
