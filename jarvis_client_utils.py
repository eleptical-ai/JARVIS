"""Validation helpers for the JARVIS desktop client's server URL."""
from urllib.parse import urlsplit, urlunsplit


def normalize_server_url(value: str) -> str:
    """Accept HTTPS URLs; allow HTTP only for explicit loopback development."""
    raw = str(value or "").strip()
    if not raw:
        raise ValueError("Enter a JARVIS server URL.")
    if any(ch.isspace() for ch in raw):
        raise ValueError("Server URL cannot contain whitespace.")
    parsed = urlsplit(raw)
    if parsed.scheme.lower() not in ("https", "http"):
        raise ValueError("Server URL must start with https://.")
    if not parsed.hostname or parsed.username is not None or parsed.password is not None:
        raise ValueError("Server URL must have a host and must not contain credentials.")
    if parsed.query or parsed.fragment:
        raise ValueError("Server URL must not contain a query string or fragment.")
    try:
        port = parsed.port
    except ValueError as exc:
        raise ValueError("Server URL has an invalid port.") from exc
    host = parsed.hostname.lower().rstrip(".")
    loopback_http = parsed.scheme.lower() == "http" and host in ("localhost", "127.0.0.1", "::1")
    if parsed.scheme.lower() != "https" and not loopback_http:
        raise ValueError("Use HTTPS. HTTP is allowed only for localhost development.")
    if port is not None and not (1 <= port <= 65535):
        raise ValueError("Server URL has an invalid port.")
    path = parsed.path.rstrip("/")
    return urlunsplit((parsed.scheme.lower(), parsed.netloc, path, "", ""))
