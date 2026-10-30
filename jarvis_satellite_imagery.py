"""Privacy-conscious satellite imagery discovery through the public Earth Search STAC API.

This module searches existing public Earth-observation scenes. It does not task
satellites, provide live video, identify people, or track individual vehicles.
"""
from __future__ import annotations

import datetime as dt
import json
import math
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

STAC_SEARCH_URL = "https://earth-search.aws.element84.com/v1/search"
ALLOWED_COLLECTIONS = {"sentinel-2-l2a", "landsat-c2-l2"}
MAX_RESPONSE_BYTES = 1_000_000


def _validate_args(args: dict) -> dict:
    bbox = args.get("bbox")
    if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
        raise ValueError("bbox must be [west, south, east, north]")
    if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) for v in bbox):
        raise ValueError("bbox coordinates must be finite numbers")
    west, south, east, north = map(float, bbox)
    if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
        raise ValueError("bbox coordinates are out of range or reversed")
    # Public imagery discovery is intended for area-level Earth observation,
    # not pinpoint surveillance of a person or private property.
    if east - west < 0.01 or north - south < 0.01:
        raise ValueError("area is too small; use an area at least 0.01 degrees wide and tall")
    if east - west > 5 or north - south > 5:
        raise ValueError("area is too large; split the search into smaller areas (maximum 5 degrees per side)")

    # Default to the latest 30-day public imagery window when dates are omitted.
    today = dt.datetime.now(dt.timezone.utc).date()
    end = args.get("end_date", today.isoformat())
    start = args.get("start_date", (today - dt.timedelta(days=30)).isoformat())
    try:
        start_date = dt.date.fromisoformat(start) if isinstance(start, str) else None
        end_date = dt.date.fromisoformat(end) if isinstance(end, str) else None
    except ValueError as exc:
        raise ValueError("dates must use YYYY-MM-DD") from exc
    if start_date is None or end_date is None or start_date > end_date:
        raise ValueError("start_date and end_date are required; start_date must not be after end_date")
    if (end_date - start_date).days > 366:
        raise ValueError("date range is limited to 366 days")

    collection = args.get("collection", "sentinel-2-l2a")
    if collection not in ALLOWED_COLLECTIONS:
        raise ValueError("collection must be sentinel-2-l2a or landsat-c2-l2")
    cloud_cover = args.get("max_cloud_cover", 30)
    if isinstance(cloud_cover, bool) or not isinstance(cloud_cover, (int, float)) or not 0 <= cloud_cover <= 100:
        raise ValueError("max_cloud_cover must be a number from 0 to 100")
    limit = args.get("limit", 5)
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 10:
        raise ValueError("limit must be an integer from 1 to 10")
    return {
        "bbox": [west, south, east, north],
        "datetime": f"{start_date.isoformat()}T00:00:00Z/{end_date.isoformat()}T23:59:59Z",
        "collection": collection,
        "max_cloud_cover": float(cloud_cover),
        "limit": limit,
    }


def search(args: dict) -> dict:
    """Return bounded scene metadata and HTTPS asset links; never fetch scene pixels."""
    if not isinstance(args, dict):
        raise ValueError("arguments must be an object")
    query = _validate_args(args)
    payload = {
        "collections": [query["collection"]],
        "bbox": query["bbox"],
        "datetime": query["datetime"],
        "limit": query["limit"],
        "query": {"eo:cloud_cover": {"lte": query["max_cloud_cover"]}},
    }
    request = Request(
        STAC_SEARCH_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "Accept": "application/geo+json",
                 "User-Agent": "JARVIS-Satellite-Imagery/1.0"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=15) as response:
            raw = response.read(MAX_RESPONSE_BYTES + 1)
        if len(raw) > MAX_RESPONSE_BYTES:
            raise RuntimeError("satellite_catalog_response_too_large")
        data = json.loads(raw.decode("utf-8"))
    except HTTPError as exc:
        raise RuntimeError(f"satellite_catalog_http_{exc.code}") from exc
    except (URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        raise RuntimeError("satellite_catalog_unavailable") from exc

    features = data.get("features", []) if isinstance(data, dict) else []
    scenes = []
    valid_features = [item for item in features if isinstance(item, dict)]
    valid_features.sort(key=lambda item: str((item.get("properties") or {}).get("datetime", "")), reverse=True)
    for feature in valid_features[:query["limit"]]:
        if not isinstance(feature, dict):
            continue
        props = feature.get("properties", {})
        if not isinstance(props, dict):
            props = {}
        assets = feature.get("assets", {})
        links = {}
        if isinstance(assets, dict):
            for name, asset in list(assets.items())[:20]:
                if not isinstance(asset, dict):
                    continue
                href = asset.get("href")
                if isinstance(href, str) and href.startswith("https://") and len(href) <= 2048:
                    links[str(name)[:80]] = href
        preview_url = next((links[key] for key in ("thumbnail", "rendered_preview", "visual") if key in links), None)
        scenes.append({
            "id": str(feature.get("id", ""))[:200],
            "collection": str(feature.get("collection", query["collection"]))[:80],
            "datetime": props.get("datetime"),
            "cloud_cover_percent": props.get("eo:cloud_cover"),
            "bbox": feature.get("bbox") if isinstance(feature.get("bbox"), list) else None,
            "preview_url": preview_url,
            "assets": links,
        })
    return {
        "provider": "Element 84 Earth Search (public STAC)",
        "status": "completed",
        "query": query,
        "scene_count": len(scenes),
        "scenes": scenes,
        "limitations": [
            "Latest-available public scenes only; this is not live imagery, live video, instantaneous capture, or a command to task a satellite.",
            "Availability, revisit frequency, resolution, cloud cover and licensing vary by collection and date.",
            "JARVIS returns scene metadata and HTTPS asset links; it does not download imagery pixels in this version.",
            "Use for area-level environmental and land-change analysis, not identification or tracking of people or private vehicles.",
        ],
    }
