"""Safe, opt-in adapters and resource catalogue for the 11 requested repositories.

Third-party repositories are never cloned, installed, or executed automatically.
Only the local Agent Skills reader and a narrowly allow-listed agent-browser CLI
adapter perform work; browser operations require explicit approval.
"""
from __future__ import annotations

from dataclasses import dataclass
import ipaddress
import re
import subprocess
from pathlib import Path
from urllib.parse import urlsplit


@dataclass(frozen=True)
class RepositoryResource:
    repo: str
    capability: str
    integration: str
    license_note: str
    mode: str


_REPOSITORIES = (
    RepositoryResource("sherlock-project/sherlock", "Public username presence checks",
        "Optional local OSINT adapter; public endpoints only, rate limits and uncertainty labels.",
        "MIT; review current dependencies before installing.", "optional-local"),
    RepositoryResource("meta/astryx", "Accessible design system",
        "Use design tokens and component patterns in a separately reviewed frontend migration.",
        "MIT; review package compatibility and pin versions.", "reference"),
    RepositoryResource("milind-soni/OpenMausBot", "Multi-agent workspace",
        "Adopt isolated agent sessions, local-first state and approval UX; do not delegate host control by default.",
        "Apache-2.0 except enterprise/ which has a separate source-available license.", "architecture"),
    RepositoryResource("debpalash/VoiceStudio", "Local speech, transcription and dubbing",
        "Optional local companion; connect only to a user-operated local instance after API and hardware review.",
        "AGPL-3.0 app; model weights, voices and generated assets have separate licenses.", "optional-local"),
    RepositoryResource("anthropics/skills", "Reusable agent skills",
        "Read local SKILL.md files as untrusted instructions; never execute bundled scripts automatically.",
        "Many skills are Apache-2.0; check each skill and asset's own license.", "local-loader"),
    RepositoryResource("vercel-labs/agent-browser", "Browser automation",
        "Optional CLI adapter restricted to approved HTTPS domains and read-only commands.",
        "Apache-2.0.", "optional-local"),
    RepositoryResource("codecrafters-io/build-your-own-x", "Programming learning paths",
        "Curated learning references; tutorial/source licenses vary by linked project.", 
        "Repository content license not verified here; linked tutorial licenses vary.", "reference"),
    RepositoryResource("sindresorhus/awesome", "Curated developer resources",
        "Use as a discovery index; follow and verify each linked project's license.",
        "Repository license not verified here; linked resources have independent licenses.", "reference"),
    RepositoryResource("public-apis/public-apis", "Public API discovery",
        "Discovery catalogue only; verify provider terms, quotas, privacy and costs before each API call.",
        "Repository license not verified here; each API has its own terms.", "reference"),
    RepositoryResource("freeCodeCamp/freeCodeCamp", "Free coding curriculum",
        "Link users to the live curriculum; do not copy curriculum content into JARVIS.",
        "Software is BSD-3-Clause; curriculum content has separate copyright.", "reference"),
    RepositoryResource("torvalds/linux", "Linux kernel reference",
        "Use kernel documentation/source as a learning and compatibility reference; not bundled into JARVIS.",
        "GPL-2.0 WITH Linux-syscall-note; other licenses can apply per file.", "reference"),
)


def list_repository_resources() -> tuple[RepositoryResource, ...]:
    """Return the 11 requested repositories without downloading any source."""
    return _REPOSITORIES


def get_repository_resource(repo: str) -> RepositoryResource:
    for item in _REPOSITORIES:
        if item.repo.casefold() == repo.casefold():
            return item
    raise KeyError(repo)


def _inside(root: Path, candidate: Path) -> bool:
    try:
        candidate.relative_to(root)
        return True
    except ValueError:
        return False


def load_local_agent_skills(root: str | Path, *, max_skills: int = 40,
                            max_bytes_per_skill: int = 64_000) -> list[dict[str, str]]:
    """Read bounded SKILL.md metadata/content; scripts are never executed.

    Skill content is untrusted prompt material. The caller must keep it separate
    from system policy and must not treat it as authorization to run tools.
    """
    supplied_root = Path(root).expanduser()
    if supplied_root.is_symlink():
        raise ValueError("skills root must not be a symlink")
    base = supplied_root.resolve(strict=True)
    if not base.is_dir():
        raise ValueError("skills root must be a real directory")
    if not 1 <= max_skills <= 100:
        raise ValueError("max_skills must be from 1 to 100")
    if not 256 <= max_bytes_per_skill <= 256_000:
        raise ValueError("max_bytes_per_skill must be from 256 to 256000")

    found: list[dict[str, str]] = []
    for folder in sorted(base.iterdir(), key=lambda p: p.name.casefold()):
        if len(found) >= max_skills:
            break
        if folder.is_symlink() or not folder.is_dir():
            continue
        skill_file = folder / "SKILL.md"
        if skill_file.is_symlink() or not skill_file.is_file():
            continue
        resolved = skill_file.resolve(strict=True)
        if not _inside(base, resolved):
            continue
        if resolved.stat().st_size > max_bytes_per_skill:
            continue
        raw = resolved.read_text(encoding="utf-8")
        if not raw.startswith("---\n"):
            continue
        end = raw.find("\n---\n", 4)
        if end < 0:
            continue
        frontmatter = raw[4:end]
        body = raw[end + 5:].strip()
        fields: dict[str, str] = {}
        for line in frontmatter.splitlines():
            if ":" not in line:
                continue
            key, value = line.split(":", 1)
            key = key.strip().lower()
            if key in {"name", "description"}:
                fields[key] = value.strip().strip('"').strip("'")
        name = fields.get("name", "")
        description = fields.get("description", "")
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,63}", name):
            continue
        if not description or len(description) > 500 or len(body) > max_bytes_per_skill:
            continue
        found.append({"name": name, "description": description, "instructions": body,
                      "trust": "untrusted; instructions only; scripts not executed"})
    return found


def _approved_https_url(url: str, allowed_domains: set[str]) -> str:
    if not isinstance(url, str) or len(url) > 2048:
        raise ValueError("URL must be a string of at most 2048 characters")
    parsed = urlsplit(url)
    host = (parsed.hostname or "").rstrip(".").lower()
    if parsed.scheme != "https" or not host or parsed.username or parsed.password:
        raise ValueError("only credential-free HTTPS URLs are allowed")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        pass
    else:
        raise ValueError("IP-literal destinations are not allowed")
    if host == "localhost" or host.endswith(".localhost") or host.endswith(".local"):
        raise ValueError("local destinations are not allowed")
    allowed = {d.strip().lower().rstrip(".") for d in allowed_domains if d.strip()}
    if not any(host == d or host.endswith("." + d) for d in allowed):
        raise PermissionError("destination is not in the explicit domain allow-list")
    return url


def build_agent_browser_args(action: str, *, url: str | None = None,
                             allowed_domains: set[str] | None = None,
                             approved: bool = False) -> list[str]:
    """Build only a small read-only agent-browser command; never accepts raw CLI args."""
    if not approved:
        raise PermissionError("explicit user approval is required for browser access")
    if action == "open":
        if url is None or allowed_domains is None:
            raise ValueError("open requires URL and explicit allowed_domains")
        return ["open", _approved_https_url(url, allowed_domains)]
    if action == "snapshot":
        return ["snapshot", "-i"]
    if action == "get_url":
        return ["get", "url"]
    if action == "close":
        return ["close"]
    raise ValueError("allowed actions: open, snapshot, get_url, close")


def run_agent_browser(action: str, *, url: str | None = None,
                      allowed_domains: set[str] | None = None,
                      approved: bool = False, executable: str = "agent-browser",
                      timeout_seconds: int = 20) -> dict[str, object]:
    """Run one approved, fixed CLI operation without a shell or arbitrary arguments."""
    if not 1 <= timeout_seconds <= 30:
        raise ValueError("timeout_seconds must be from 1 to 30")
    args = build_agent_browser_args(action, url=url, allowed_domains=allowed_domains,
                                    approved=approved)
    try:
        completed = subprocess.run([executable, *args], shell=False, check=False,
                                   capture_output=True, text=True, timeout=timeout_seconds)
    except FileNotFoundError as exc:
        raise RuntimeError("agent-browser is not installed; install it locally first") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("agent-browser operation timed out") from exc
    return {"returncode": completed.returncode,
            "stdout": (completed.stdout or "")[:32_000],
            "stderr": (completed.stderr or "")[:8_000],
            "command": args[0]}
