# JARVIS Roadmap

This roadmap tracks completion evidence, not just implementation. A checked item means the stated work has been completed; deployment and device checks remain separate.

## Current verified snapshot — 2026-10-29

- [x] AppDeploy companion dashboard currently reports ready at https://jarvis-zv7efv.v2.appdeploy.ai/ (snapshot `1793158371568`), with no frontend/network/backend QA errors in that snapshot. This does not prove the separate Render AI gateway is healthy.
- [x] Main branch head audited: `d00a3053f2b6ead59e30c880f67cf09b9d18e587` (2026-10-28). TASKS.md, SECURITY.md, relevant smoke code/workflow, open issues/PRs, Actions, and release assets were inspected.
- [ ] **Live AI provider blocker remains open** ([issue #15](https://github.com/vivekshende812/JARVIS/issues/15)): scheduled smoke run [40751979783](https://github.com/vivekshende812/JARVIS/actions/runs/40751979783) passed health HTTP 200 but public chat failed with HTTP 502 `AI_PROVIDER_HTTP_503`. Provider configuration/quota has not been safely verified.
- [x] Draft [PR #40](https://github.com/vivekshende812/JARVIS/pull/40), commit `b62c80742af4cdd382f273d2ee3a809ca0159541`, makes live smoke health-only by default; a real AI request requires repository variable `JARVIS_LIVE_CHAT_NO_CHARGE_CONFIRMED=true` after the operator verifies no-charge eligibility and quota. CI passed: [JARVIS 124 + 4 tests](https://github.com/vivekshende812/JARVIS/actions/runs/40817981086), [Python/Excel 44 tests](https://github.com/vivekshende812/JARVIS/actions/runs/40817981158), [Eleptical 41 CPU tests](https://github.com/vivekshende812/JARVIS/actions/runs/40817981130). This is a cost-safety gate, not proof of live inference.
- [x] Latest main-branch Eleptical CI run [40723525600](https://github.com/vivekshende812/JARVIS/actions/runs/40723525600) succeeded with training gated. No training run or trained weights are verified; the published Eleptical archive is a retrieval/knowledge snapshot.
- [x] Android debug APK and Windows EXE plus SHA-256 sidecars are present in [the client release](https://github.com/vivekshende812/JARVIS/releases/tag/jarvis-client-builds-latest); both remain development artifacts and physical-device validation is pending.
- [ ] No separate Eleptical repository was found among repositories visible to the authenticated account; Eleptical implementation remains inside JARVIS.
- [ ] Client E2E on physical Android/Windows devices, full deployed API verification, and a complete security review remain pending.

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
