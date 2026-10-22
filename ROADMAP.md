# JARVIS Roadmap

This roadmap tracks completion evidence, not just implementation. A checked item means the stated work has been completed; deployment and device checks remain separate.

## Current verified snapshot — 2026-10-22

- [x] Main-branch Python regression tests passed after sanitized provider diagnostics were added (84 tests passed; Actions run [39805357436](https://github.com/vivekshende812/JARVIS/actions/runs/39805357436)).
- [x] Main-branch Python and Excel checks passed after the same commit (Actions run [39805357437](https://github.com/vivekshende812/JARVIS/actions/runs/39805357437)).
- [x] Web chat now translates known upstream AI-provider 502/503/504 errors into a clearer user-facing message (same commit).
- [x] Android debug APK and Windows EXE artifacts were produced successfully from commit `760fcb12f327c138737059e21a9400fa7d5a70fe` (Actions run [39802489563](https://github.com/vivekshende812/JARVIS/actions/runs/39802489563)). These are build artifacts, not proof of installation or runtime behavior.
- [x] Added bounded retries for transient 502/503/504 responses in the live AI smoke check and unit tests; merged as commit `fab9626a9b1772634ee47714cd375cb4188e88de`.
- [ ] **Blocking release issue (tracked in [issue #15](https://github.com/vivekshende812/JARVIS/issues/15)):** live health returns HTTP 200, but the live chat smoke test still fails after three attempts with `HTTP 502 (AI_PROVIDER_HTTP_503)` (Actions run [39804222730](https://github.com/vivekshende812/JARVIS/actions/runs/39804222730)). The cloud gateway is reachable; its configured AI provider is not completing chat requests. Check the hosting provider's runtime logs, provider status/quota, API-key validity, configured base URL, and model availability in the hosting dashboard. Never paste or commit the secret key. Rerun the live smoke workflow after the owner fixes provider configuration or the upstream outage.
- [ ] Install and test the APK on a real Android device.
- [ ] Install and test the Windows EXE on a target PC.
- [ ] Verify the deployed web UI, authenticated API, memory, document analysis, reverse-engineering tool, and reverse-engagement draft flow end-to-end.


- [x] Hybrid AI router merged from [PR #16](https://github.com/vivekshende812/JARVIS/pull/16): local Ollama plus optional hosted Gemini, Groq, OpenRouter free-model route, and Mistral; optional OpenAI, Claude, and DeepSeek; ordered automatic failover; tests for provider registration and Ollama-to-Gemini fallback passed before merge (Actions runs [39806739464](https://github.com/vivekshende812/JARVIS/actions/runs/39806739464) and [39806739237](https://github.com/vivekshende812/JARVIS/actions/runs/39806739237)).
- [x] Set Render blueprint defaults to `AI_PROVIDER=hybrid` and `JARVIS_AI_FREE_ONLY=true`; include the hybrid-router test suite in the Render build command. Local Ollama is opt-in so cloud deployments do not incorrectly treat the host's loopback as the user's PC.
- [x] Make readiness report unconfigured when no eligible hosted key or explicitly enabled local Ollama is available; add regression tests for this case.
- [x] Add regression tests for cloud-safe free mode and explicit local Ollama fallback; latest main Python suites and Python/Excel checks passed (Actions runs [39807482767](https://github.com/vivekshende812/JARVIS/actions/runs/39807482767) and [39807482831](https://github.com/vivekshende812/JARVIS/actions/runs/39807482831)).
- [ ] Configure actual server-side free-provider keys in hosting settings; the repository cannot create provider accounts or secrets. Free tiers have quotas and model availability can change.
- [ ] Verify deployed Render settings, live automatic failover, and client builds end-to-end.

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
