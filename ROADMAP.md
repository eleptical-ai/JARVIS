# JARVIS Roadmap

This roadmap tracks completion evidence, not just implementation. A checked item means the stated work has been completed; deployment and device checks remain separate.

## Current verification snapshot — 2026-10-31

- Current default branch `main` head: `2df5519d0af6d98d48772ca5cc3fef0c3e083736` (Android home UI redesign).
- Latest observed main-branch Actions runs on that SHA failed: live smoke [41110950690](https://github.com/vivekshende812/JARVIS/actions/runs/41110950690), continuous knowledge refresh [41092281114](https://github.com/vivekshende812/JARVIS/actions/runs/41092281114), client build [41091077007](https://github.com/vivekshende812/JARVIS/actions/runs/41091077007), security scans [41091076915](https://github.com/vivekshende812/JARVIS/actions/runs/41091076915), JARVIS tests [41091077349](https://github.com/vivekshende812/JARVIS/actions/runs/41091077349), and Python/Excel [41091077032](https://github.com/vivekshende812/JARVIS/actions/runs/41091077032). Job step summaries were unavailable and the job-log endpoint returned 404 `BlobNotFound`; exact failure causes are not established. Do not infer a code regression without logs.
- The main live-smoke workflow still calls `/api/public-chat` on schedule and relevant main pushes. Latest scheduled run [41110950690](https://github.com/vivekshende812/JARVIS/actions/runs/41110950690) failed. This run did not initiate a hosted AI request.
- Fresh current-main draft [PR #55](https://github.com/vivekshende812/JARVIS/pull/55), branch `safety/live-smoke-no-charge-mainline-2026-10-31`, ports the health-only-by-default gate and mocked tests from stale PR #40. Latest code commit at creation: `a53fea956cdca5defdad2e03245169090a56295b`. It is 4 commits ahead / 0 behind `main`; The first current-main CI attempts failed within seconds with no step summaries; GitHub job-log downloads returned 404 `BlobNotFound`. No test result is established. Reinspect the checks in GitHub or retry only when logs/runners are available before merge. The opt-in variable `JARVIS_LIVE_CHAT_NO_CHARGE_CONFIRMED=true` is an operator attestation, not provider-side billing proof. Leave it unset until no-charge eligibility and quota are independently verified.
- PR #40 is 60 commits behind main; PRs #39/#43 are 60 behind; PR #53 is 5 behind. They remain open/draft and were not merged. PR #53's prior CI is branch-only evidence and does not prove the current main build or Render deployment.
- AppDeploy `jarvis-zv7efv` reports `ready` at snapshot `1793378336287`; the latest QA snapshot has no frontend/network/backend errors. Its backend secret list is empty. This does not prove Render health or live AI inference.
- Render service/deploy/log access is blocked because no workspace is selected. The connector lists `My Workspace` but explicitly requires the user to choose a workspace; this non-interactive run did not select it or change service settings.
- Accessible owner repositories: `desktop-tutorial`, `Sigma-Web-Dev-course`, and `JARVIS`. No separate Eleptical repository was found. Eleptical remains inside JARVIS; retrieval snapshots are not trained weights, and GPU training remains gated.
- The existing daily JARVIS/Eleptical automation remains enabled. Other enabled automations monitor UI deployment and APK build availability; no duplicate schedule was created. Daily runs are periodic, not a persistent 24/7 worker.
- No external Codex/Gemini CLI or coding-agent integration was exposed; none was invoked.

| Feature | Status | Remaining work | Evidence / risk | Next action |
|---|---|---|---|---|
| Live-smoke no-charge gate | Implemented, CI blocked/unverified on PR #55 | Wait for PR checks and review | Mocked tests only; main remains unguarded until merge | Review PR #55; keep opt-in unset |
| Main Actions failures | Failed, cause unverified | Obtain accessible job logs / rerun only after diagnosis | Logs unavailable (404 BlobNotFound) | Diagnose exact failed steps before code changes |
| Render build/test isolation | Proposed on stale PRs | Port/review against current main and deploy | Render workspace inaccessible | User selects workspace before service inspection |
| Live provider inference | Blocked | Verify provider key/model/quota and no-charge eligibility | AppDeploy secrets empty; no live request | Secure host-side setup only after no-charge verification |
| Eleptical training | Blocked | Licensed reviewed dataset, held-out evaluation, free GPU runner | CPU/retrieval evidence is not trained weights | Keep GPU gate closed |
| Android/Windows E2E | Implemented/build evidence only | Physical-device validation | No device access in this run | Test on target hardware |

- PR #50 current head `b279382c2834a0866650ede8058c13788c146aba` is 5 commits behind main. `jarvis_sms_gateway.py` and its test are absent in that checkout, and the workflow conditionally skips optional SMS compile/tests unless both files exist. Latest JARVIS, Python/Excel, Eleptical CPU, and Android check runs succeeded on that PR head; no SMS feature tests ran.
- PR #55 current-main CI attempts failed without step summaries; job-log downloads returned 404 `BlobNotFound`. The gate remains implemented but unverified until the checks can be inspected or rerun successfully.

## Current verified snapshot — 2026-10-22

- [x] AppDeploy JARVIS web dashboard is deployed and reports ready at https://jarvis-zv7efv.v2.appdeploy.ai/; latest QA snapshot reported no frontend or backend errors.
- [x] Latest main-branch JARVIS tests passed on commit `d482d3a73724ca5cf3567eab2d50e99515c4f070` (Actions run [39812270016](https://github.com/vivekshende812/JARVIS/actions/runs/39812270016)).
- [x] Latest Python and Excel checks passed on the same commit (Actions run [39812269820](https://github.com/vivekshende812/JARVIS/actions/runs/39812269820)).
- [x] Android debug APK built successfully and artifact downloaded from Actions run [39812269555](https://github.com/vivekshende812/JARVIS/actions/runs/39812269555). The Android client now opens the active AppDeploy dashboard. Device installation/runtime test remains pending.
- [x] Windows desktop installer built successfully and artifact downloaded from the same Actions run [39812269555](https://github.com/vivekshende812/JARVIS/actions/runs/39812269555). The Windows client now opens the active AppDeploy dashboard. Target-PC installation/runtime test remains pending.
- [x] Repaired Android SDK CI setup after identifying a broken-pipe exit during SDK license acceptance; corrected workflow successfully built the APK.
- [x] Hybrid AI router is merged from [PR #16](https://github.com/vivekshende812/JARVIS/pull/16): local Ollama plus optional hosted Gemini, Groq, OpenRouter, and Mistral routes; optional OpenAI, Claude, and DeepSeek; ordered automatic failover.
- [x] Render blueprint defaults use `AI_PROVIDER=hybrid` and `JARVIS_AI_FREE_ONLY=true`; local Ollama remains explicit opt-in for cloud deployments.
- [x] AppDeploy GitHub overview now uses a server-side encrypted `GITHUB_TOKEN`, reports an honest not-configured state, and does not fabricate private repository statistics. GitHub token entry is still pending, so live private-repository metadata is not yet connected.
- [ ] **Blocking release issue (tracked in [issue #15](https://github.com/vivekshende812/JARVIS/issues/15)):** prior live cloud smoke checks found HTTP 502/503 from the upstream AI provider. Configure a valid server-side provider key, verify model/quota, and rerun the live smoke workflow. Never paste or commit API keys.
- [ ] Complete secure GitHub token entry and verify private repository read access with least-privilege permissions. Never paste the token into chat.
- [ ] Install and smoke-test the APK on a real Android device and the Windows installer on a target PC.
- [ ] Verify deployed web UI/API, memory, document analysis, reverse-engineering tool, and reverse-engagement draft flow end-to-end.

## 1. Stabilize the existing project

- [x] Add and pass local HTTP regression tests for missing API-token configuration, malformed JSON, and CORS allow-list behavior (PR #10).
- [x] Fix DuckDuckGo web-search result whitespace normalization and verify the regression test in GitHub Actions.
- [ ] Verify deployed cloud health, authentication, CORS, rate limits, and AI-provider configuration.
- [ ] Test web chat, memory behavior, allow-listed tools, and document analysis.
- [ ] Keep risky actions behind explicit approval; do not expose arbitrary shell or code execution.

## 2. Validate client builds

- [x] Produce Android debug APK and Windows EXE build artifacts.
- [ ] Install and smoke-test the Android debug APK on a real device.
- [ ] Install and smoke-test the Windows desktop EXE on a target PC.
- [x] Document installation, configuration, troubleshooting, and known limitations.
- [ ] Verify voice capture, speech recognition, spoken responses, and immediate stop commands, including Hindi/Hinglish variants.

## 3. Improve the assistant experience

- [ ] Improve conversational memory with clear user control over what is stored.
- [ ] Improve voice reliability and interruption/stop-command priority.
- [x] Add clearer web-chat error messages for known upstream provider outages.
- [ ] Add regression tests for frontend provider-error messaging and broader connection/quota states.
- [ ] Add regression tests for core workflows and supported languages.

## 4. Reverse Engineering Tool

**Status:** Static-analysis tool is registered and has regression coverage; deployed UI/API verification remains pending.

- [x] Add bounded static file triage for caller-supplied files up to 5 MiB.
- [x] Detect common file signatures, calculate SHA-256/MD5 hashes, list bounded printable strings, and preview ZIP/APK metadata without executing the sample.
- [x] Register the tool in the allow-listed registry.
- [x] Add regression tests for basic analysis and invalid base64 input.
- [ ] Verify the deployed API and web UI expose and invoke the tool end-to-end.
- [ ] Consider PE sections/imports and DEX/ELF metadata only with bounded parsers and tests.

## 5. Reverse Engagement Tool

**Status:** Safe suggestion-only prototype is registered and unit-tested. Platform integrations, live discovery, and publishing are not implemented.

Goal: discover relevant conversations or communities and help prepare thoughtful, user-approved engagement, not spam.

- [x] Accept user-supplied public-post text and generate reply suggestions/engagement plans without posting.
- [x] Add unit and local HTTP regression coverage for suggestion-only behavior and invalid input.
- [ ] Implement platform-specific discovery only through official APIs and in accordance with platform rules.
- [ ] Target platforms: Instagram, YouTube, and LinkedIn; confirm API permissions/availability for each integration.
- [ ] Require explicit user review and confirmation before sending any post, comment, follow, or message.
- [ ] Add rate limits, duplicate-action prevention, audit logs, and a clear pause/stop control.
- [ ] Verify deployed `/api/tools` and `/api/tools/run` paths end-to-end.
- [ ] Add tests for consent, permissions, rate limits, errors, and stop behavior.

## 6. OpenAI Platform: Deep Research + Thinking

**Status:** Responses adapter, explicit research routing, citation extraction, mocked tests, and CI/deployment build checks are merged to `main`; live provider verification remains incomplete.

- [x] Add a dedicated OpenAI Responses API adapter while preserving existing provider modes.
- [x] Add configurable reasoning effort with basic validation.
- [x] Add explicit research mode with hosted web search and source citation extraction.
- [x] Test mocked success, missing keys, invalid reasoning effort, HTTP authentication failures, citations, quota/rate-limit responses, timeouts, malformed payloads, and oversized responses.
- [ ] Configure a valid server-side OpenAI API key and model if selecting this provider; never commit keys or bundle them into clients.
- [ ] Verify live chat and research requests against the selected provider/model.
- [ ] Bound tool calls, response sizes, rate limits, and per-request cost.
- [ ] Document API billing/quotas and rollback steps.

## 7. Release readiness

- [x] Main-branch Python regression and Python/Excel checks passed on the current merge.
- [x] Android debug APK and Windows EXE artifacts built successfully.
- [ ] Resolve live AI provider failure and pass the live cloud smoke test.
- [ ] Verify deployment and end-to-end behavior; a passing build alone is insufficient.
- [ ] Check secret handling and ensure API keys/tokens are not committed.
- [ ] Test supported clients on real target devices.
- [ ] Publish a release checklist and list experimental features.

## Definition of “complete”

JARVIS is release-ready only after automated checks pass, live cloud chat works, the deployed web/API flows are verified, and supported clients are tested on target devices. Features dependent on external provider keys, platform approvals, or quotas must be clearly documented.
