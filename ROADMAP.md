# JARVIS Roadmap

## Current verification snapshot — 2026-10-29

- Default branch `main` remains at `d00a3053f2b6ead59e30c880f67cf09b9d18e587`; no PR was merged during this run.
- Draft PR #39, [Separate Render builds from tests and run CI on stacked PRs](https://github.com/vivekshende812/JARVIS/pull/39), removes the unit-test suite from the Render build command and enables JARVIS test workflow runs for stacked PRs. It does not itself fix the five reported Render-build test failures.
- Follow-up branch `fix/render-test-isolation-2026-10-29` makes the gateway and security HTTP test fixtures independent of inherited hybrid-provider environment variables and conditionally runs task-engine regression tests when those files exist in a stacked checkout. CI passed on follow-up head `5fe4ba4f5e51f1429f4e12f53d17cedcebba0b34`: 123 JARVIS tests + 4 AI Council tests and 41 Eleptical CPU tests. The conditional task-engine step skipped because its source/tests are not present in this checkout. The separate task-engine PR #29's current head `0a45dc01161e6ce3ce0f822c024e031c25d813b0` passed 143 JARVIS tests + 4 AI Council tests, including task-engine suites. This does not prove the conditional step's positive branch in a stacked merge checkout; no assertion was weakened.
- AppDeploy reports `ready` for https://jarvis-zv7efv.v2.appdeploy.ai/ at snapshot `1793158371568`; its backend secret list is empty. This is not evidence of live AI inference.
- Current Render service/deploy/log evidence was unavailable because the Render connector requires a workspace to be selected and the workspace has not been explicitly confirmed. No Render changes were made.
- The existing daily JARVIS + Eleptical automation is a periodic fallback, not continuous 24/7 execution. No persistent worker/queue/heartbeat has been verified, and no paid resource was provisioned.
- No separate Eleptical repository was found in the accessible owner repository list. Training remains gated; no trained weights are verified.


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
