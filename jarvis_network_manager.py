"""Free-first, cross-platform network status and diagnostics for JARVIS.

This module never changes network settings, scans nearby Wi-Fi, stores credentials,
or runs shell commands. It reports OS-visible interfaces and probes fixed public
endpoints with short timeouts. It cannot activate satellite service or bypass an ISP.
"""
from __future__ import annotations

import platform
import socket
import time

PROBES = (("1.1.1.1", 443, "Cloudflare TCP"), ("8.8.8.8", 53, "Google DNS TCP"))
TIMEOUT_SECONDS = 2.0


def _interfaces() -> list[dict]:
    rows = []
    try:
        names = socket.if_nameindex()
    except (OSError, AttributeError):
        names = []
    for index, name in names[:64]:
        lower = name.lower()
        if lower.startswith(("lo", "loopback")):
            kind = "loopback"
        elif any(token in lower for token in ("wlan", "wifi", "wi-fi", "wl")):
            kind = "wifi (name-based guess)"
        elif any(token in lower for token in ("wwan", "rmnet", "cell", "pdp")):
            kind = "mobile (name-based guess)"
        elif any(token in lower for token in ("eth", "en", "usb", "lan")):
            kind = "wired/other (name-based guess)"
        else:
            kind = "unknown"
        rows.append({"name": name[:64], "index": index, "kind": kind})
    return rows


def _local_route_address() -> str | None:
    # UDP connect selects a route and local interface address; it sends no payload.
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("1.1.1.1", 53))
        address = sock.getsockname()[0]
        return address if address and not address.startswith("127.") else None
    except OSError:
        return None
    finally:
        sock.close()


def _probe(host: str, port: int, label: str) -> dict:
    started = time.monotonic()
    try:
        with socket.create_connection((host, port), timeout=TIMEOUT_SECONDS):
            elapsed_ms = round((time.monotonic() - started) * 1000, 1)
        return {"name": label, "reachable": True, "latency_ms": elapsed_ms}
    except OSError:
        return {"name": label, "reachable": False, "latency_ms": None}


def status(_: dict | None = None) -> dict:
    interfaces = _interfaces()
    local_address = _local_route_address()
    probes = [_probe(host, port, label) for host, port, label in PROBES]
    internet = any(item["reachable"] for item in probes)
    has_non_loopback = any(item["kind"] != "loopback" for item in interfaces)
    if internet:
        mode = "online"
    elif local_address or has_non_loopback:
        mode = "local_network_or_captive_portal"
    else:
        mode = "offline_or_no_route"
    return {
        "mode": mode,
        "internet_reachable": internet,
        "local_route_available": bool(local_address),
        "local_address": local_address,
        "interfaces": interfaces,
        "probes": probes,
        "platform": platform.system() or "unknown",
        "free": True,
        "credentials_collected": False,
        "note": "Interface type is best-effort. A failed probe can mean firewall, captive portal or temporary endpoint outage; it does not prove that every internet route is down. This tool does not enable satellite internet.",
    }


def diagnostics(_: dict | None = None) -> dict:
    result = status({})
    result["diagnostic_summary"] = (
        "Internet reachable through the current system network."
        if result["internet_reachable"] else
        "No tested public endpoint responded. Check Wi-Fi/mobile data/router, captive portal, firewall or ISP."
    )
    result["recommendation"] = (
        "JARVIS can use online providers when configured; keep offline/local mode available."
        if result["internet_reachable"] else
        "Use offline/local features until a network is available. No paid service is started."
    )
    return result
