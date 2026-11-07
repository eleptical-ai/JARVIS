# JARVIS Roadmap

## Current verified snapshot — 2026-11-06

- Current `main`: `f5b84fde7621ab00fe52055b4ec0a8545861c4eb`.
- JARVIS tests [42157896220](https://github.com/vivekshende812/JARVIS/actions/runs/42157896220), Python/Excel [42157896274](https://github.com/vivekshende812/JARVIS/actions/runs/42157896274), and security scans [42157896237](https://github.com/vivekshende812/JARVIS/actions/runs/42157896237) passed. The Windows EXE job passed, but Android APK compilation failed.
- The first Android failure was the LiteRT-LM minimum SDK requirement (23 versus required 24); main commit `f5b84fd` raised `minSdk` to 24. The subsequent build exposed a second exact failure: Java target 1.8 versus Kotlin target 17.
- Draft [PR #66](https://github.com/vivekshende812/JARVIS/pull/66) aligns Java/Kotlin targets at 17 and adds a read-only Android PR build workflow. Android build [42159816842](https://github.com/vivekshende812/JARVIS/actions/runs/42159816842) succeeded on `b54ce329eb18ed44dfb22bf0c95ee4ad048de58b`: Gradle build, APK ZIP integrity, package ID `com.vivekshende.jarvis`, and debug signature all passed. Workflow commit `3804ffe0654f666b2e11a7cc0d8f36925692286d` adds a SHA-256 sidecar and 14-day Actions artifact; follow-up run [42160014167](https://github.com/vivekshende812/JARVIS/actions/runs/42160014167) succeeded: APK build, ZIP/package/signature checks, SHA-256 verification, and 14-day artifact upload passed. Artifact ID `13476003728`; APK SHA-256 `b223c9f468df1e3d6dae8fc2cd8534356bc667e8f7e855fe82fa415497ff27a3`. It is a debug build; physical-device installation is still unverified. Gitleaks passed; CodeQL was still in progress at last check.
- [PR #65](https://github.com/vivekshende812/JARVIS/pull/65) is merged and adds Qwen3 0.6B INT4 on-device chat via LiteRT-LM. The model is downloaded on first use (approximately 347 MB), not bundled. Runtime and device tests remain pending; this is not full offline-tool parity.
- Main's scheduled live smoke still invokes hosted AI chat after health checks. Health-only protection in PR #57 remains unmerged; no hosted AI request was initiated during this audit.
- AppDeploy ready snapshot: `1793768717244`, zero QA frontend/network/backend errors, no backend secrets. Live AI inference remains unverified. Render remains unverified because workspace selection is required.
- Main branch protection is disabled (`protected=false`); not changed in this run. No separate Eleptical repository or trained weights were found. No external coding agent/CLI was available.

This roadmap tracks completion evidence, not just implementation. A checked item means the stated work has been completed; deployment and device checks remain separate.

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


## 2026-11-07 — Android offline model integrity (draft PR #67)

- Pinned the Qwen3 0.6B INT4 no-think download to upstream Hugging Face commit `6aa2daf8aba4aa456797fb8040b36a3948bcfda7` and its published LFS size/SHA-256.
- Added a streaming 64 KiB SHA-256 verifier; the Android app verifies the file on the IO dispatcher and fails closed before LiteRT-LM engine initialization.
- Added five JVM unit cases and wired `testDebugUnitTest` into the Android PR build workflow.
- [Android PR build 42337644849](https://github.com/vivekshende812/JARVIS/actions/runs/42337644849) passed unit tests, APK assembly, package/signature checks, ZIP integrity, and checksum-sidecar verification. Artifact [13560222548](https://github.com/vivekshende812/JARVIS/actions/runs/42337644849/artifacts/13560222548) expires 2026-11-21.
- Gitleaks passed; CodeQL was still running when this note was written. Code/test commit: `d4b1c334e2a1715f1373d4c0d9b43d2df38568f7`.
- Remaining: physical-device installation and actual model download/inference. The model binary is not bundled in the APK. Android minSdk 24 excludes the Samsung J2's current Android 5.1/API 22; do not claim compatibility with that phone.
- PR #67 is stacked on [PR #66](https://github.com/vivekshende812/JARVIS/pull/66); review and merge the base PR first, then retarget/revalidate this PR. No production merge or deployment occurred.
