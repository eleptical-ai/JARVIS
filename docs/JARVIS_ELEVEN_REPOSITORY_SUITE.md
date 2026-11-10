# JARVIS: 11-repository capability suite

This change adds a bounded local integration layer and a reference catalogue for all
11 repositories requested in the conversation. It does **not** vendor, clone, or
silently install their source code.

## What is implemented

- A dependency-free catalogue for all 11 repositories, including the integration
  mode and license boundary.
- A local Agent Skills reader for Anthropic-style `SKILL.md` folders. It bounds
  file size/count, rejects symlinks and invalid metadata, returns instructions as
  untrusted text, and never runs bundled scripts.
- A narrow `agent-browser` CLI adapter. It requires explicit approval and an
  exact domain allow-list for navigation. Only `open`, `snapshot`, `get url`,
  and `close` are accepted. It does not expose click/fill/submit/download/eval,
  raw CLI arguments, or shell execution. It uses bounded timeouts and output.
- Unit tests for catalogue coverage, skill parsing, approval, URL restrictions,
  and shell-free subprocess invocation.

## Repository-by-repository adoption

| Repository | JARVIS adoption | Current boundary |
|---|---|---|
| sherlock-project/sherlock | Public username presence research | Optional local tool; no private-account access or identity certainty |
| meta/astryx | Accessible design patterns and tokens | Reference only; no frontend replacement or dependency added |
| milind-soni/OpenMausBot | Multi-agent workspace and approval architecture | Architecture reference; no host-control runtime imported |
| debpalash/VoiceStudio | Local speech, transcription and dubbing | Companion reference; no model download or voice cloning activated |
| anthropics/skills | Local skills format reader | Implemented; instructions remain untrusted and scripts are not run |
| vercel-labs/agent-browser | Browser automation | Implemented narrow CLI adapter; approved HTTPS domains and read-only actions only |
| codecrafters-io/build-your-own-x | Learning paths for implementing systems | Reference links only; linked tutorials retain their own licenses |
| sindresorhus/awesome | Curated developer resource discovery | Reference only; individual linked project licenses still apply |
| public-apis/public-apis | API discovery catalogue | Reference only; provider terms, quota, privacy and price must be checked per API |
| freeCodeCamp/freeCodeCamp | Free coding curriculum | Link to live curriculum; do not copy curriculum content |
| torvalds/linux | Kernel architecture and compatibility reference | Reference only; no kernel source or binaries bundled |

## License and safety notes

- VoiceStudio's application is AGPL-3.0; its model weights, voice assets and generated
  content can have separate licenses. Clone a voice only with the speaker's consent.
- Anthropic's repository states that many skills are Apache-2.0, but each skill and
  asset must be checked individually.
- OpenMausBot is Apache-2.0 except its `enterprise/` subtree, which has separate terms.
- freeCodeCamp software is BSD-3-Clause; curriculum content has separate copyright.
- Linux is GPL-2.0 WITH Linux-syscall-note, and other licenses may apply per file.
- The licenses for build-your-own-x, awesome and public-apis were not verified in
  this integration review. Their content is not copied into JARVIS.
- Browser automation can encounter logged-in state or sensitive pages. Use a separate
  browser profile, restrict allowed domains, and approve each invocation. Do not
  navigate to payment, account-security, or destructive-action pages with this adapter.

## Use

Run the focused tests:

```bash
python -m unittest -v test_jarvis_external_repository_suite
```

Read local skills:

```python
from jarvis_external_repository_suite import load_local_agent_skills
skills = load_local_agent_skills("path/to/skills")
```

Use the browser adapter only after installing the official `agent-browser` CLI
yourself and reviewing its version and security model:

```python
from jarvis_external_repository_suite import run_agent_browser
result = run_agent_browser(
    "open",
    url="https://docs.example.com/",
    allowed_domains={"example.com"},
    approved=True,
)
```

No repository installation, model download, voice cloning, external API request,
account lookup, browser action, or deployment occurs merely by importing this module.
