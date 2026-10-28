# JARVIS Roadmap

This roadmap tracks completion evidence, not just implementation. A checked item means the stated work has been completed; deployment and device checks remain separate.

## Current verified snapshot — 2026-10-28

- [x] AppDeploy JARVIS dashboard reports ready at https://jarvis-zv7efv.v2.appdeploy.ai/ (snapshot `1793158371568`) with no QA frontend/network/backend errors. Its backend secret list is empty; this is a separate AppDeploy app and does not reveal Render environment settings or prove the Render AI service is healthy.
- [x] Latest observed main head `d00a3053f2b6ead59e30c880f67cf09b9d18e587` passed [JARVIS tests run 40662177122](https://github.com/vivekshende812/JARVIS/actions/runs/40662177122).
- [x] Python/Excel checks passed on the same main head (Actions run [40662177548](https://github.com/vivekshende812/JARVIS/actions/runs/40662177548)).
- [x] Android debug APK was published in Actions run [39812269555](https://github.com/vivekshende812/JARVIS/actions/runs/39812269555); it predates current main head and is not yet rebuilt from `d00a3053f2b6ead59e30c880f67cf09b9d18e587`. Device installation/runtime test remains pending.
- [x] Windows EXE was published in Actions run [39812269555](https://github.com/vivekshende812/JARVIS/actions/runs/39812269555); it is unsigned, predates current main head, and is not yet rebuilt from `d00a3053f2b6ead59e30c880f67cf09b9d18e587`. Target-PC installation/runtime test remains pending.
- [x] Repaired Android SDK CI setup after identifying a broken-pipe exit during SDK license acceptance; corrected workflow successfully built the APK.
- [x] Hybrid AI router is merged from [PR #16](https://github.com/vivekshende812/JARVIS/pull/16): local Ollama plus optional hosted Gemini, Groq, OpenRouter, and Mistral routes; optional OpenAI, Claude, and DeepSeek; ordered automatic failover.
- [x] Render blueprint defaults use `AI_PROVIDER=hybrid` and `JARVIS_AI_FREE_ONLY=true`; local Ollama remains explicit opt-in for cloud deployments.
- [x] AppDeploy GitHub overview now uses a server-side encrypted `GITHUB_TOKEN`, reports an honest not-configured state, and does not fabricate private repository statistics. GitHub token entry is still pending, so live private-repository metadata is not yet connected.
- [ ] **Blocking release issue (tracked in [issue #15](https://github.com/vivekshende812/JARVIS/issues/15)):** latest observed push smoke run [40625038609](https://github.com/vivekshende812/JARVIS/actions/runs/40625038609) returned health HTTP 200 but chat HTTP 502 / `AI_PROVIDER_HTTP_503`; scheduled run [40565538325](https://github.com/vivekshende812/JARVIS/actions/runs/40565538325) returned chat HTTP 502 / `AI_PROVIDER_ERROR_TimeoutError`. Both used earlier commits than current main `d00a3053f2b6ead59e30c880f67cf09b9d18e587`, so current deployment state remains unverified. Render environment/secret access is not available through the connected tools. Confirm deployment, free-only provider eligibility and quota in Render, then rerun the existing smoke workflow. Do not send another live chat request until provider cost/quota settings are verified; never paste or commit API keys.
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


## Automated security checks — 2026-10-28

- [x] Added free scheduled/manual/PR security scanning on branch `security/free-scanning-2026-10-28`, PR #30: [workflow source](https://github.com/vivekshende812/JARVIS/blob/security/free-scanning-2026-10-28/.github/workflows/security-checks.yml).
- [x] First run [40667460821](https://github.com/vivekshende812/JARVIS/actions/runs/40667460821) completed dependency audit successfully with zero known vulnerabilities in the installed CI environment, and found one high/high Bandit B324 finding at `jarvis_reverse_engineering.py:73`; the workflow correctly failed rather than hiding it.
- [x] Marked the MD5 value as a non-security compatibility fingerprint in [commit be200e4](https://github.com/vivekshende812/JARVIS/commit/be200e40a7759dff074b77117eda8586cc0d381a) and added hash-output regression assertions in [commit 72a3bcd](https://github.com/vivekshende812/JARVIS/commit/72a3bcd4e8a9ef7efa572770f7fa6db8e9974457).
- [x] Latest fully verified head `19efdf18a580761b9dbfd20ad7bf640524e358b4` passed [security scan 40672535345](https://github.com/vivekshende812/JARVIS/actions/runs/40672535345) with zero known vulnerabilities in the installed CI environment and zero Bandit findings at the configured high/high threshold; [JARVIS tests 40672535243](https://github.com/vivekshende812/JARVIS/actions/runs/40672535243) passed (123 Python + 4 AI Council tests); [Python/Excel checks 40672535202](https://github.com/vivekshende812/JARVIS/actions/runs/40672535202) passed (44 tests plus compile/manifest checks); [Eleptical CI 40672535169](https://github.com/vivekshende812/JARVIS/actions/runs/40672535169) passed with GPU training skipped. Subsequent docs-only commits are rechecked by the same workflows. Gitleaks is separate in PR #28; no full-history secret-scan result is claimed by PR #30.
