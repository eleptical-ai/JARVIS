# JARVIS / ELEPTICAL — Trending repository capability adoption

This plan tracks the ten repositories supplied by the project owner. It adopts useful
capabilities, not wholesale code copies. All integrations are opt-in and remain disabled
until a concrete adapter, tests, threat model and license review are complete.

## Capability map

| Source | Capability to evaluate | Integration boundary |
|---|---|---|
| [sherlock-project/sherlock](https://github.com/sherlock-project/sherlock) | Public username-presence audit | Public endpoints only; rate limits, uncertainty, evidence links; no private-account access or identity claims |
| [morluto/rea](https://github.com/morluto/rea) | Evidence-led reverse engineering | Only software the user owns or is authorized to inspect; sandbox; no DRM/login/anti-cheat bypass |
| [meta/astryx](https://github.com/facebook/astryx) | Accessible React design system patterns | Evaluate React 19 / StyleX compatibility with current frontend before adopting packages |
| [mimusic-org/mimusic](https://github.com/mimusic-org/mimusic) | Optional personal media server | Documented API only; user-owned media; explicit credentials and network exposure settings |
| [storytold/craft-anything](https://github.com/storytold/craft-anything) | Inspect → build → compare → verify workflow | Clean-room output, evidence, sandboxed dependency installs and approvals |
| [ccch1mneyyy/dsh-Go](https://github.com/ccch1mneyyy/dsh-Go) | Android companion and remote-host UX | Separate app/protocol boundary; explicit pairing, scoped permissions, stop control and action approvals |
| [anefzaoui/misterdownloadmanager](https://github.com/anefzaoui/misterdownloadmanager) | Managed download queue | URL validation, destination allowlist, size limits, checksum and scanning hooks |
| [anomalyco/rune](https://github.com/anomalyco/rune) | Native UI prototype | Isolated benchmark/prototype; do not replace existing web/mobile UI without a migration decision |
| [NotRexed/Hookshot](https://github.com/NotRexed/Hookshot) | Separate game-runtime launcher/reference | Not an AI capability; excluded from the core runtime. Requires user-owned game data and separate build |
| [milind-soni/OpenMausBot](https://github.com/milind-soni/OpenMausBot) | Multi-agent workspace patterns | Local-first agent sessions, per-agent model choice, isolated compute and approvals |

## License and provenance gate

The repositories do not share one license. Public source summaries currently identify
MIT for REA and Rune, MIT for Astryx, MIT/Apache-2.0 for Craft Anything, AGPL-3.0 for
DSH Go, GPL-3.0-or-later for Mister Download Manager, GPL-3.0-or-later for Hookshot,
and Apache-2.0 for OpenMausBot's open-source edition (with a separately licensed
enterprise directory). The exact license files and all transitive assets/dependencies
must be rechecked at the pinned commit before copying or redistributing any code.
The MiMusic and Sherlock license status must also be verified from their repository
license files before code reuse. Prefer clean-room adapters over copying source.
Do not mix GPL/AGPL code into JARVIS binaries without a deliberate compatibility review.

## Implementation status

The companion Python registry `jarvis_trending_integrations.py` catalogs all ten
capabilities and fails closed: it does not install, enable, download, or execute any
third-party code. Tests verify approval gates and the explicit Hookshot exclusion.
This is an inventory/safety scaffold, not completion of all ten product integrations.

## Recommended implementation sequence

1. Inspect the existing frontend/backend and select compatible UI primitives (Astryx vs Rune; do not combine two competing UI stacks blindly).
2. Add a safe public-profile audit adapter with explicit user confirmation and request throttling.
3. Add sandboxed, evidence-backed inspect/build/verify tools (REA/Craft Anything concepts).
4. Add multi-agent workspace and task approvals (OpenMausBot concepts) using existing JARVIS/Eleptical planner and checkpoint store.
5. Add authenticated Android companion protocol; remote desktop actions remain off until paired and approved.
6. Add personal media server and managed downloads as optional plugins.
7. Evaluate Hookshot only as a separate game project, not as JARVIS functionality.

## Global safeguards

- No automatic third-party installation, model downloads, cloud provisioning or paid API use.
- Never commit API keys, OAuth tokens, private media, personal data or downloaded datasets.
- Use allowlisted workspaces, sandboxed builds, bounded network requests, timeouts and audit logs.
- Ask before remote-control, file deletion, publishing, account changes or other high-impact actions.
- Keep existing JARVIS features/data; use feature branches and draft PRs until CI and review pass.
