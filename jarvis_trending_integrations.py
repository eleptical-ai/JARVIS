"""Safe capability registry for reviewed integrations inspired by trending projects.

This registry does not install or execute third-party repositories. Each capability
is metadata until a separately reviewed adapter is implemented and enabled.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class IntegrationStatus(str, Enum):
    PLANNED = "planned"
    PROTOTYPE = "prototype"
    DISABLED = "disabled"
    EXCLUDED = "excluded"


@dataclass(frozen=True)
class Capability:
    capability_id: str
    source_repo: str
    feature: str
    status: IntegrationStatus
    trust_boundary: str
    requires_user_approval: bool = False


_CAPABILITIES = (
    Capability("public_username_audit", "sherlock-project/sherlock",
               "Opt-in checks for a username against public profile pages; no login, scraping of private content, or identity assertion.",
               IntegrationStatus.PLANNED, "Public endpoints only; rate limits, source links, uncertainty labels and user confirmation.", True),
    Capability("authorized_reverse_engineering", "morluto/rea",
               "Evidence-led inspection of software, binaries and runtime behavior that the user owns or is authorized to analyze.",
               IntegrationStatus.PLANNED, "Isolated workspace; no DRM, login, anti-cheat or access-control bypass.", True),
    Capability("accessible_design_system", "meta/astryx",
               "Accessible component patterns, design tokens, dark themes and agent-friendly UI conventions.",
               IntegrationStatus.PLANNED, "Adopt compatible design ideas only after frontend stack and package-license review.", False),
    Capability("personal_media_server", "mimusic-org/mimusic",
               "Optional media-library discovery and playback integration through documented APIs.",
               IntegrationStatus.PLANNED, "User-owned media and explicit server URL/token; no media copying or public exposure.", True),
    Capability("build_inspect_verify", "storytold/craft-anything",
               "Agent workflow to inspect authorized software, build a clean-room alternative, compare results and report evidence.",
               IntegrationStatus.PLANNED, "Sandbox builds; dependency install approval; preserve attribution and third-party licenses.", True),
    Capability("mobile_remote_companion", "ccch1mneyyy/dsh-Go",
               "Optional Android companion patterns for chat, voice, plugin panels and authenticated remote-host sessions.",
               IntegrationStatus.PLANNED, "Separate companion boundary; explicit pairing, scoped permissions, visible stop control and action approvals.", True),
    Capability("managed_downloads", "anefzaoui/misterdownloadmanager",
               "Download queue concepts: pause/resume, progress, checksums and per-file destination controls.",
               IntegrationStatus.PLANNED, "Safe URL validation, size limits, malware scanning hooks and user-selected destinations.", True),
    Capability("native_ui_prototype", "anomalyco/rune",
               "Evaluate a separate native UI prototype for performance and accessibility; do not replace the current frontend by default.",
               IntegrationStatus.PLANNED, "Isolated prototype; pin dependency revisions and measure platform support.", False),
    Capability("game_runtime_launcher", "NotRexed/Hookshot",
               "Optional launcher/documentation entry for a separately built game recompilation; not part of the AI engine.",
               IntegrationStatus.EXCLUDED, "Requires user's own legally obtained game data; never bundle/share copyrighted game assets.", True),
    Capability("multi_agent_workspace", "milind-soni/OpenMausBot",
               "Multi-agent workspace patterns with separate sessions, model selection, local-first state and approval surfaces.",
               IntegrationStatus.PLANNED, "No implicit host control; sandbox by default, explicit opt-in and audit logs.", True),
)


def list_capabilities(*, include_excluded: bool = True) -> tuple[Capability, ...]:
    """Return immutable integration metadata; no third-party code is executed."""
    if include_excluded:
        return _CAPABILITIES
    return tuple(item for item in _CAPABILITIES if item.status is not IntegrationStatus.EXCLUDED)


def get_capability(capability_id: str) -> Capability:
    for item in _CAPABILITIES:
        if item.capability_id == capability_id:
            return item
    raise KeyError(capability_id)


def enable_capability(capability_id: str, *, user_approved: bool = False) -> Capability:
    """Fail closed: this registry never enables or executes adapters."""
    item = get_capability(capability_id)
    if item.status is IntegrationStatus.EXCLUDED:
        raise PermissionError("capability is explicitly excluded from the integrated runtime")
    if item.requires_user_approval and not user_approved:
        raise PermissionError("explicit user approval is required")
    raise RuntimeError("no reviewed adapter is installed; metadata cannot enable execution")
