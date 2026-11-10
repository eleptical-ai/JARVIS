"""Provider-neutral multi-cloud failover primitives for Eleptical.

No provider credentials or real cloud API calls are included. Concrete adapters
must use user-authorized accounts, least-privilege scopes, provider terms,
explicit budgets, and encrypted transport/storage.
"""
from __future__ import annotations
import hashlib
from dataclasses import dataclass
from typing import Protocol, Iterable

class StorageAdapter(Protocol):
    provider_id: str
    def put(self, key: str, data: bytes) -> None: ...
    def get(self, key: str) -> bytes: ...
    def health(self) -> bool: ...

@dataclass(frozen=True)
class ReplicaResult:
    key: str
    checksum: str
    written: tuple[str, ...]
    failed: tuple[str, ...]
    durable: bool

class NoHealthyReplicaError(RuntimeError):
    pass

class MultiCloudStorage:
    """Replicate writes and retrieve the first checksum-valid healthy replica."""
    def __init__(self, adapters: Iterable[StorageAdapter], *, min_write_copies: int = 2):
        self.adapters = tuple(adapters)
        if not self.adapters:
            raise ValueError("at least one authorized storage adapter is required")
        ids = [a.provider_id for a in self.adapters]
        if any(not isinstance(x, str) or not x.strip() for x in ids) or len(ids) != len(set(ids)):
            raise ValueError("provider IDs must be unique non-empty strings")
        if isinstance(min_write_copies, bool) or not isinstance(min_write_copies, int):
            raise ValueError("min_write_copies must be an integer")
        if not 1 <= min_write_copies <= len(self.adapters):
            raise ValueError("min_write_copies must be between 1 and adapter count")
        self.min_write_copies = min_write_copies

    def put(self, key: str, data: bytes) -> ReplicaResult:
        if not isinstance(key, str) or not key or len(key) > 1024 or ".." in key.split("/"):
            raise ValueError("key must be a safe relative object key")
        if not isinstance(data, bytes):
            raise TypeError("data must be bytes")
        digest = hashlib.sha256(data).hexdigest()
        written, failed = [], []
        for adapter in self.adapters:
            try:
                if not adapter.health():
                    raise ConnectionError("provider unhealthy")
                adapter.put(key, data)
                written.append(adapter.provider_id)
            except Exception:
                failed.append(adapter.provider_id)
        return ReplicaResult(key, digest, tuple(written), tuple(failed),
                             len(written) >= self.min_write_copies)

    def get(self, key: str, expected_sha256: str) -> bytes:
        if not isinstance(expected_sha256, str) or len(expected_sha256) != 64:
            raise ValueError("expected_sha256 must be a SHA-256 hex digest")
        for adapter in self.adapters:
            try:
                if not adapter.health():
                    continue
                data = adapter.get(key)
                if hashlib.sha256(data).hexdigest() == expected_sha256:
                    return data
            except Exception:
                continue
        raise NoHealthyReplicaError("no healthy replica returned checksum-valid data")
