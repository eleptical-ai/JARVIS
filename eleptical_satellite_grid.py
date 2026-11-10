"""Provider-neutral, metadata-only satellite catalogue for ELEPTICAL.

This module discovers and indexes satellite metadata from explicitly configured
adapters. It does not establish radio links, authenticate to spacecraft, receive
restricted telemetry, or issue commands/uplinks.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Iterable, Mapping, Protocol


class SatelliteCategory(str, Enum):
    COMMUNICATIONS = "communications"
    NAVIGATION = "navigation"
    WEATHER = "weather"
    EARTH_OBSERVATION = "earth_observation"
    REMOTE_SENSING_RADAR = "remote_sensing_radar"
    SCIENTIFIC = "scientific"
    SPACE_WEATHER = "space_weather"
    ASTRONOMY = "astronomy"
    SEARCH_AND_RESCUE = "search_and_rescue"
    IOT_M2M = "iot_m2m"
    AMATEUR_RADIO = "amateur_radio"
    DATA_RELAY = "data_relay"
    TECHNOLOGY_DEMONSTRATION = "technology_demonstration"
    CREWED_SPACEFLIGHT = "crewed_spaceflight"
    LUNAR_PLANETARY = "lunar_planetary"
    SPACE_SITUATIONAL_AWARENESS = "space_situational_awareness"
    DEFENCE_RESTRICTED = "defence_restricted"
    OTHER = "other"


class AccessLevel(str, Enum):
    PUBLIC = "public"
    AUTHORIZED = "authorized"
    RESTRICTED = "restricted"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class SatelliteRecord:
    catalog_id: str
    name: str
    operator: str
    category: SatelliteCategory
    orbit: str = "unknown"
    source: str = "unknown"
    access_level: AccessLevel = AccessLevel.UNKNOWN
    metadata: Mapping[str, str] = field(default_factory=dict)


class SatelliteMetadataAdapter(Protocol):
    """Read-only adapter contract for a satellite metadata catalogue."""

    @property
    def provider_id(self) -> str: ...

    def fetch_catalog(self) -> Iterable[SatelliteRecord]: ...


class SatelliteCatalog:
    """In-memory catalogue with explicit provider registration and safe queries."""

    def __init__(self) -> None:
        self._adapters: dict[str, SatelliteMetadataAdapter] = {}
        self._records: dict[str, SatelliteRecord] = {}

    @property
    def providers(self) -> tuple[str, ...]:
        return tuple(sorted(self._adapters))

    def register(self, adapter: SatelliteMetadataAdapter) -> None:
        provider_id = adapter.provider_id.strip()
        if not provider_id or provider_id in self._adapters:
            raise ValueError("provider_id must be non-empty and unique")
        self._adapters[provider_id] = adapter

    def sync(self, provider_id: str) -> int:
        """Import metadata from one registered adapter; no spacecraft commands."""
        if provider_id not in self._adapters:
            raise KeyError(f"unknown satellite metadata provider: {provider_id}")
        imported = 0
        for record in self._adapters[provider_id].fetch_catalog():
            self._validate_record(record)
            # Restricted records may appear in public catalogues as metadata, but
            # this catalogue never grants access to their payloads or controls.
            self._records[record.catalog_id] = record
            imported += 1
        return imported

    def search(
        self,
        *,
        category: SatelliteCategory | None = None,
        operator: str | None = None,
        public_only: bool = False,
    ) -> tuple[SatelliteRecord, ...]:
        results = self._records.values()
        if category is not None:
            results = (r for r in results if r.category == category)
        if operator is not None:
            needle = operator.casefold()
            results = (r for r in results if needle in r.operator.casefold())
        if public_only:
            results = (r for r in results if r.access_level == AccessLevel.PUBLIC)
        return tuple(sorted(results, key=lambda r: (r.name.casefold(), r.catalog_id)))

    @staticmethod
    def _validate_record(record: SatelliteRecord) -> None:
        if not isinstance(record, SatelliteRecord):
            raise TypeError("adapters must return SatelliteRecord objects")
        for field_name in ("catalog_id", "name", "operator", "source"):
            value = getattr(record, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")
        if not isinstance(record.category, SatelliteCategory):
            raise ValueError("category must be a SatelliteCategory")
        if not isinstance(record.access_level, AccessLevel):
            raise ValueError("access_level must be an AccessLevel")


class SatelliteCommandGateway:
    """Deliberately closed command boundary until a separately reviewed,
    operator-authorized implementation is supplied.

    Metadata discovery is supported; command/uplink/control operations are not.
    """

    def send_command(self, *_args: object, **_kwargs: object) -> None:
        raise PermissionError(
            "satellite commands are disabled; use the satellite operator's "
            "approved control system and authorization process"
        )
