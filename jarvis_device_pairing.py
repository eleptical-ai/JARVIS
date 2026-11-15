"""Consent-based device pairing and capability registry for JARVIS.

This module manages pairing credentials only. It deliberately does not execute
OS actions, expose a remote-control port, or grant capabilities implicitly.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import secrets
import tempfile
import threading
import time
import uuid
from pathlib import Path

SUPPORTED_PLATFORMS = frozenset({"android", "windows"})
SUPPORTED_CAPABILITIES = frozenset({
    "app_launch", "ui_automation", "clipboard_read", "clipboard_write",
    "scoped_files_read", "scoped_files_write", "media_control",
})
_CODE_TTL_SECONDS = 300
_MAX_DEVICES = 25
_NAME_RE = re.compile(r"^[^\x00-\x1f\x7f]{1,80}$")


class PairingError(ValueError):
    """A pairing request or device credential was invalid or unauthorized."""


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _valid_name(value: object) -> str:
    if not isinstance(value, str) or not _NAME_RE.fullmatch(value.strip()):
        raise PairingError("device_name_invalid")
    return value.strip()


def _valid_capabilities(values: object) -> list[str]:
    if not isinstance(values, list) or len(values) > len(SUPPORTED_CAPABILITIES):
        raise PairingError("capabilities_invalid")
    if any(not isinstance(item, str) for item in values):
        raise PairingError("capabilities_invalid")
    normalized = sorted(set(values))
    if len(normalized) != len(values) or not set(normalized).issubset(SUPPORTED_CAPABILITIES):
        raise PairingError("capabilities_unsupported")
    return normalized


class DevicePairingRegistry:
    """Single-owner registry. Persist to a private local path when configured."""

    def __init__(self, storage_path: str | os.PathLike | None = None,
                 clock=time.time, code_ttl: int = _CODE_TTL_SECONDS):
        self._path = Path(storage_path).expanduser() if storage_path else None
        self._clock = clock
        self._code_ttl = max(60, min(int(code_ttl), 900))
        self._lock = threading.RLock()
        self._state = {"pairings": {}, "devices": {}}
        if self._path and self._path.exists():
            self._load()

    def _load(self):
        if self._path.is_symlink():
            raise PairingError("registry_path_must_not_be_symlink")
        try:
            raw = self._path.read_text(encoding="utf-8")
            data = json.loads(raw)
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise PairingError("registry_unreadable") from exc
        if not isinstance(data, dict) or not isinstance(data.get("pairings"), dict) or not isinstance(data.get("devices"), dict):
            raise PairingError("registry_invalid")
        if len(data["devices"]) > _MAX_DEVICES or len(data["pairings"]) > _MAX_DEVICES:
            raise PairingError("registry_limit_exceeded")
        self._state = data

    def _save(self):
        if self._path is None:
            return
        self._path.parent.mkdir(parents=True, exist_ok=True)
        if self._path.is_symlink():
            raise PairingError("registry_path_must_not_be_symlink")
        fd, temp_name = tempfile.mkstemp(prefix=".jarvis-devices-", dir=str(self._path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(self._state, stream, separators=(",", ":"), sort_keys=True)
                stream.flush()
                os.fsync(stream.fileno())
            try:
                os.chmod(temp_name, 0o600)
            except OSError:
                pass
            os.replace(temp_name, self._path)
            try:
                os.chmod(self._path, 0o600)
            except OSError:
                pass
        finally:
            if os.path.exists(temp_name):
                os.unlink(temp_name)

    def create_pairing_code(self, requested_capabilities: list[str] | None = None,
                           approved_capabilities: list[str] | None = None) -> dict:
        """Create a one-use code with owner-approved capabilities fixed before pairing."""
        capabilities = _valid_capabilities(requested_capabilities or [])
        approved = _valid_capabilities(approved_capabilities or [])
        if not set(approved).issubset(capabilities):
            raise PairingError("capability_not_requested")
        with self._lock:
            now = self._clock()
            self._state["pairings"] = {
                key: item for key, item in self._state["pairings"].items()
                if item["expires_at"] > now
            }
            if len(self._state["pairings"]) >= _MAX_DEVICES:
                raise PairingError("too_many_pending_pairings")
            code = secrets.token_urlsafe(6).replace("-", "").replace("_", "").upper()
            code = code[:8]
            self._state["pairings"][_digest(code)] = {
                "expires_at": now + self._code_ttl,
                "requested_capabilities": capabilities,
                "approved_capabilities": approved,
            }
            self._save()
            return {"code": code, "expires_in": self._code_ttl,
                    "requested_capabilities": capabilities}

    def pair_device(self, code: str, name: str, platform: str) -> dict:
        """Consume a pairing code once; capabilities require an explicit owner grant."""
        if not isinstance(code, str) or not re.fullmatch(r"[A-Z0-9]{6,8}", code.strip().upper()):
            raise PairingError("pairing_code_invalid")
        name = _valid_name(name)
        platform = platform.lower() if isinstance(platform, str) else ""
        if platform not in SUPPORTED_PLATFORMS:
            raise PairingError("platform_unsupported")
        with self._lock:
            key = _digest(code.strip().upper())
            pairing = self._state["pairings"].get(key)
            if not pairing or pairing["expires_at"] <= self._clock():
                self._state["pairings"].pop(key, None)
                self._save()
                raise PairingError("pairing_code_expired_or_invalid")
            # Device clients cannot grant themselves permissions. Use only the
            # owner-approved capability set captured when the code was created.
            approved = list(pairing.get("approved_capabilities", []))
            if len(self._state["devices"]) >= _MAX_DEVICES:
                raise PairingError("device_limit_reached")
            credential = secrets.token_urlsafe(32)
            device_id = str(uuid.uuid4())
            self._state["devices"][device_id] = {
                "name": name, "platform": platform,
                "credential_hash": _digest(credential),
                "capabilities": approved, "created_at": self._clock(),
                "last_seen": None, "revoked": False,
            }
            del self._state["pairings"][key]
            self._save()
            return {"device_id": device_id, "credential": credential,
                    "name": name, "platform": platform,
                    "capabilities": approved}

    def authenticate_device(self, device_id: str, credential: str,
                            required_capability: str | None = None) -> dict:
        if not isinstance(credential, str) or not credential or len(credential) > 512:
            raise PairingError("device_credential_invalid")
        if not isinstance(device_id, str) or len(device_id) > 64:
            raise PairingError("device_revoked_or_unknown")
        with self._lock:
            device = self._state["devices"].get(device_id)
            if not device or device.get("revoked"):
                raise PairingError("device_revoked_or_unknown")
            supplied = _digest(credential)
            if not hmac.compare_digest(device["credential_hash"], supplied):
                raise PairingError("device_credential_invalid")
            if required_capability is not None:
                if required_capability not in SUPPORTED_CAPABILITIES or required_capability not in device["capabilities"]:
                    raise PairingError("capability_not_granted")
            device["last_seen"] = self._clock()
            self._save()
            return self._public_device(device_id, device)

    def revoke_device(self, device_id: str) -> dict:
        with self._lock:
            device = self._state["devices"].get(str(device_id))
            if not device:
                raise PairingError("device_not_found")
            device["revoked"] = True
            device["credential_hash"] = ""
            device["capabilities"] = []
            self._save()
            return self._public_device(device_id, device)

    def list_devices(self) -> list[dict]:
        with self._lock:
            return [self._public_device(device_id, item)
                    for device_id, item in self._state["devices"].items()]

    @staticmethod
    def _public_device(device_id: str, item: dict) -> dict:
        return {"device_id": device_id, "name": item["name"],
                "platform": item["platform"], "capabilities": list(item["capabilities"]),
                "created_at": item["created_at"], "last_seen": item["last_seen"],
                "revoked": bool(item["revoked"])}
