# JARVIS Roadmap

## Current verified snapshot — 2026-11-03

- Current `main`: `c73f05191434982d68f486380b7c5a598b714a5f`. JARVIS, Python/Excel, Eleptical pipeline, and security workflows passed on the main push (runs [41283569755](https://github.com/vivekshende812/JARVIS/actions/runs/41283569755), [41283569731](https://github.com/vivekshende812/JARVIS/actions/runs/41283569731), [41283569745](https://github.com/vivekshende812/JARVIS/actions/runs/41283569745), [41283569753](https://github.com/vivekshende812/JARVIS/actions/runs/41283569753)).
- Scheduled Eleptical CPU CI [41543492370](https://github.com/vivekshende812/JARVIS/actions/runs/41543492370) and knowledge refresh [41543152933](https://github.com/vivekshende812/JARVIS/actions/runs/41543152933) passed on 2026-11-02. Optional GPU training was skipped.
- Scheduled live smoke [41537832424](https://github.com/vivekshende812/JARVIS/actions/runs/41537832424) failed because live chat returned HTTP 502 `AI_PROVIDER_ERROR_TimeoutError` after a successful HTTP 200 health check. The current-main workflow still sends a hosted AI request; health and inference must remain separate.
- PR #57 [health-only smoke guard and worker-test CI](https://github.com/vivekshende812/JARVIS/pull/57) has current-head JARVIS, Python/Excel and Eleptical tests passing; Gitleaks passed and CodeQL was still running. Its earlier code-head CodeQL analysis completed but SARIF upload was unavailable because repository code scanning is disabled. PR remains draft/unmerged.
- PR #59 [cross-platform worker manifest path validation](https://github.com/vivekshende812/JARVIS/pull/59), stacked on PR #57, passed 60 Eleptical CPU tests including the new Windows path traversal regression; Gitleaks passed and CodeQL was still running at audit time. Not merged.
- SMS is PR #52 stacked on satellite PR #50. The SMS source and test files exist on PR #52's head, and its CI passed 136 JARVIS tests (including 5 SMS tests), 4 AI Council tests, and the Android debug build. PR #52 is 9 commits behind its parent; PR #50 is 19 commits behind current main. Twilio live access is not configured or verified.
- Task-engine tests passed in the stacked PR #44 checkout: 150 JARVIS tests plus 4 AI Council tests, including task-engine, task API and task worker suites. PR #44 remains stacked on PR #29. PR #53's conditional positive branch remains unverified because its checkout and current main lack the three task-engine source/test files.
- AppDeploy v40 remains marked ready, but logs show provider HTTP 503 and later HTTP 429; secret list is empty and live inference is unverified. Render service status remains unverified because no workspace is selected.
- PR #39/#43 are 74 commits behind current main; PR #53/#50 are 19 behind; Android PR #56 is 14 behind. Rebase and rerun checks before review or merge.
- No separate Eleptical repository, connected volunteer workers, free GPU runner, reviewed fine-tuning corpus, or trained Eleptical weights are verified. Retrieval snapshots are not model training.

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
