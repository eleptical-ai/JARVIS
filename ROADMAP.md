# JARVIS Roadmap

## Current verified snapshot — 2026-11-05

- Current `main`: `c73f05191434982d68f486380b7c5a598b714a5f`. Latest scheduled main Eleptical CI [41916325206](https://github.com/vivekshende812/JARVIS/actions/runs/41916325206) and knowledge refresh [41915396209](https://github.com/vivekshende812/JARVIS/actions/runs/41915396209) passed.
- Main live smoke [41908156313](https://github.com/vivekshende812/JARVIS/actions/runs/41908156313) failed: health HTTP 200, but hosted `/api/public-chat` returned HTTP 502 `AI_PROVIDER_HTTP_503` on all three attempts. Main remains exposed to scheduled hosted requests until PR #57 or an equivalent guard is reviewed and merged. No hosted request was initiated by this audit.
- PR #57 is open, non-draft and unreviewed; head `b407c76c3f1ea946fa972c0828fb2199c0a6ac64`, 12 ahead / 0 behind. Its health-only default and mocked tests are CI-verified, but not active on main.
- PR #61 code/test head `cb78be8931d6ee64eae421078f7d69e11731bc45`, 11 ahead / 0 behind. Eleptical 61 tests, JARVIS 146 + 4 AI Council, Python/Excel 49 and Gitleaks passed in runs [41967317291](https://github.com/vivekshende812/JARVIS/actions/runs/41967317291), [41967317293](https://github.com/vivekshende812/JARVIS/actions/runs/41967317293), [41967317292](https://github.com/vivekshende812/JARVIS/actions/runs/41967317292), and [41967317289](https://github.com/vivekshende812/JARVIS/actions/runs/41967317289). CodeQL was still in progress at this update; repository code-scanning upload is disabled.
- The dataset auditor now preserves bounded provenance/license summaries for exact duplicate prompt/response rows and rejects duplicates carrying conflicting license identifiers. This prevents the audit report from silently omitting a source/license record.
- Task-engine positive conditional CI is verified in stacked PR #44 [run 40854335466](https://github.com/vivekshende812/JARVIS/actions/runs/40854335466): 150 JARVIS + 4 AI Council tests, including task-engine, API and worker suites. PR #44 remains 38 ahead / 74 behind main; task engine is not integrated into main.
- AppDeploy ready snapshot `1793768717244`, QA frontend/network/backend errors zero; backend secrets empty. Render remains unverified because workspace confirmation is required. Android/Windows release assets are from 28 October and device tests are pending.
- No separate Eleptical repository, reviewed licensed training corpus, trained weights, free GPU runner, or held-out evaluation is verified.


## Current verified snapshot — 2026-11-04

- Current `main` is `c73f05191434982d68f486380b7c5a598b714a5f`. Scheduled Eleptical CI [41719917635](https://github.com/vivekshende812/JARVIS/actions/runs/41719917635) and knowledge refresh [41719004191](https://github.com/vivekshende812/JARVIS/actions/runs/41719004191) passed; main live smoke [41711437972](https://github.com/vivekshende812/JARVIS/actions/runs/41711437972) failed because the hosted public-chat request returned HTTP 502 `AI_PROVIDER_ERROR_TimeoutError` after a successful health check.
- PR #57 is the current-main health-only smoke guard and Render build/test separation proposal; its JARVIS, Python/Excel, Eleptical, Gitleaks and CodeQL analysis checks passed. CodeQL SARIF could not be persisted because repository code scanning is disabled.
- PR #59 adds cross-platform worker-manifest path validation and passed 60 Eleptical CPU tests plus Gitleaks/CodeQL analysis; it remains stacked on PR #57.
- PR #61 ports dataset-audit resource bounds to current main. Its Eleptical 60, JARVIS 146 + 4 AI Council, Python/Excel 49 and Gitleaks checks passed. CodeQL was still running at this snapshot. It remains a draft and is not active on main.
- Task-engine conditional CI's positive path is verified on stacked PR #44: 150 JARVIS tests + 4 AI Council tests passed, including task-engine, task-API and worker suites. The task-engine code is not merged to main.
- AppDeploy is ready at snapshot `1793756056608` with zero QA frontend/network/backend errors; backend secrets are empty. Render health is unverified because no workspace was selected.
- Eleptical remains inside JARVIS; no separate repository, reviewed licensed training corpus, trained weights, free GPU runner, or held-out evaluation is verified.

## Eleptical dataset audit resource bounds — 2026-11-04

- [x] Implemented and CI-tested in [draft PR #61](https://github.com/vivekshende812/JARVIS/pull/61): 50 MiB source cap, 80,000-byte bounded line reads/draining, 50,000 unique-example cap, capped diagnostics/provenance summaries, invalid UTF-8 rejection, source-overwrite protection, and strict integer validation for `min_examples`.
- [x] Added resource-bound regression tests and corrected Eleptical workflow path filters so both the source script and nested test file trigger CI on push and pull request. Eleptical CI passed 60 tests on head `f1e6bf80fc63c4aac52f825d316189702349e2fb` ([run 41769101577](https://github.com/vivekshende812/JARVIS/actions/runs/41769101577)).
- This audits/splits human-reviewed JSONL only. It does not create licensed data, run training, provision a GPU, or produce model weights. PR #61 remains draft/unmerged.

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
