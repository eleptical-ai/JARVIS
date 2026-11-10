# JARVIS Roadmap

## Current implementation audit — 2026-11-09

- Current main: `c259937a7381886c7d50dec509926287609761d4`. PR #68 (health-only-by-default live smoke) and PR #69 (gateway test isolation) are merged.
- Verified on current main: JARVIS 147 + 4 AI Council tests, Python/Excel 49, Eleptical CPU 52, Gitleaks, CodeQL, and scheduled knowledge refresh all passed. The live smoke returned health HTTP 200 and skipped AI chat because the no-charge confirmation variable was empty; live inference remains unverified.
- Eleptical worker-registry source and tests exist on main, but the current CPU workflow neither invoked that test module nor triggered for worker-file changes. Draft [PR #70](https://github.com/vivekshende812/JARVIS/pull/70) adds cross-platform path checks and CI coverage. On latest head `ce4f4b5b0446fb5703591b4720701177dc9d74e7`, Eleptical CPU CI passed 60 tests including all 8 worker tests; JARVIS 147 + 4 and Python/Excel 49 also passed. Gitleaks passed; CodeQL remains in progress. PR remains draft and unmerged.
- AppDeploy is ready with no QA frontend/network/backend errors and no backend secrets. Render service logs/health remain unverified because no workspace was selected. Main branch protection remains disabled.
- Android/Windows build artifacts exist, but real-device validation is incomplete. Android PRs #66/#67 require rebasing against current main; Samsung J2 Android 5.1/API 22 remains below the offline LiteRT build's API 24 minimum.
- No separate Eleptical repository, reviewed/licensed fine-tuning corpus, trained weights, free GPU runner, current-main task engine, or persistent 24/7 worker is verified.


## Current verification snapshot — 2026-11-08

- Current `main` head: `f5b84fde7621ab00fe52055b4ec0a8545861c4eb`.
- Latest scheduled live smoke [run 42401039719](https://github.com/vivekshende812/JARVIS/actions/runs/42401039719) failed at `/api/health`: the exact job log reports a read timeout after the script's 90-second request timeout. The script did not reach `/api/public-chat`; this run does not establish an AI-provider failure.
- Draft [PR #68](https://github.com/vivekshende812/JARVIS/pull/68) ports the health-only-by-default smoke behavior onto current `main`. The implementation and six mocked regression tests are present; see the follow-up CI evidence below. The repository variable `JARVIS_LIVE_CHAT_NO_CHARGE_CONFIRMED` is operator attestation only, not independent billing proof. Do not set it or send hosted AI requests unless provider, account, model and quota have independently been verified as no-charge.
- Older smoke proposals are stale relative to current `main`: PR #55 is 18 commits behind; PR #57 is 4 commits behind. Their diffs were inspected, but neither was merged.
- Scheduled Eleptical CPU/readiness [run 42406886673](https://github.com/vivekshende812/JARVIS/actions/runs/42406886673) passed: the CPU unit-test job and no-GPU training-readiness job succeeded; optional LoRA training was skipped.
- Scheduled knowledge refresh [run 42406461602](https://github.com/vivekshende812/JARVIS/actions/runs/42406461602) passed all steps, including bounded English/Hindi ingestion, source-backed retrieval checks and snapshot persistence.
- AppDeploy `jarvis-zv7efv` reports ready at snapshot `1793768717244`, with no frontend/network/backend QA errors. Its backend secret list is empty. This is not evidence of live AI inference.
- Render workspace listing returned one workspace, but no workspace was selected in this non-interactive run; service, deploy, event, log and health data remain unverified.
- Android draft [PR #67](https://github.com/vivekshende812/JARVIS/pull/67), head `0d33a64626278b86a5a64524c9ba2f404d2d1c61`, passed its Android unit-test task, debug APK build, package/signature checks, checksum preparation and artifact upload in [run 42337886935](https://github.com/vivekshende812/JARVIS/actions/runs/42337886935). Artifact ID `13559499773` expires 2026-11-21. This is PR-branch evidence only; physical-device installation and inference remain unverified.
- Android PR #67 sets `minSdk 24`; the user's Samsung J2 SM-J200G is Android 5.1/API 22, so this LiteRT-LM build is not compatible with that phone. A separate legacy-compatible route is still needed.
- Main branch protection reports `protected=false`. No settings were changed. No separate Eleptical repository, licensed reviewed fine-tuning corpus, free GPU runner or trained weights were found. Task-engine source/tests are absent from current main. Daily automation is periodic; no persistent 24/7 worker is verified.
- Accessible repositories under the owner remain `desktop-tutorial`, `Sigma-Web-Dev-course`, and `JARVIS`; Eleptical continues inside JARVIS.

### PR #68 CI follow-up — 2026-11-08

- On PR head `20222857d2c952c8c1f80f99043fc3628d9124c0`, GitHub Actions passed [JARVIS tests](https://github.com/vivekshende812/JARVIS/actions/runs/42446743763): 147 JARVIS tests plus 4 AI Council tests, including all six mocked live-smoke tests.
- [Python/Excel checks](https://github.com/vivekshende812/JARVIS/actions/runs/42446743779) passed 49 tests; [Eleptical CPU CI](https://github.com/vivekshende812/JARVIS/actions/runs/42446743740) passed 52 tests. The optional GPU training job was skipped.
- [Gitleaks](https://github.com/vivekshende812/JARVIS/actions/runs/42446743783) passed with no leaks in Git history or working tree. CodeQL analysis was still in progress at the last check; do not mark the security workflow fully passed until its final job conclusion is available.
- These are GitHub Actions results on the PR branch, not local test execution, a merge, a deployment, or live AI inference.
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


## 10 November 2026 — verified status update

- **Verified on main:** PR #68 made scheduled live smoke health-only by default; latest main run `42718616017` returned health HTTP 200 and skipped AI chat because the no-charge attestation variable was empty. Live inference remains unverified.
- **Verified on main:** PR #69 isolated gateway tests from deployment provider settings. Latest scheduled Eleptical CPU run `42723657239` passed 52 tests; knowledge refresh `42723473397` passed.
- **Implemented and CI-verified on draft PR #70:** cross-platform manifest traversal rejection and inclusion of the distributed-worker suite (60 Eleptical tests). PR #70 is 10 commits ahead / 0 behind current main; review/merge is still required.
- **Implemented and CI-verified on stacked draft PR #71:** unique private same-directory temp files, flush/fsync, atomic registry replacement and failure cleanup; 62 Eleptical tests passed on code/test head `be3e65e789353ff69ba0c0b359f836c91d99c1a1`. Gitleaks passed and CodeQL analysis completed successfully on PR #71's code/test head in run `42754500118`; SARIF remains ephemeral because repository code-scanning upload is unavailable. Later documentation-only commits were not separately CI-tested.
- **Not verified:** actual volunteer-worker registration/remote execution, durable multi-process task queue, continuous heartbeat, Android/Windows device behavior, Render dashboard health, and live provider inference.
- **Blocked:** task-engine implementation is not on main. PR #29/#44 are 91 commits behind current main; they require a careful current-main port, renewed security review and fresh CI rather than a direct merge.
- **Training remains gated:** no reviewed/licensed fine-tuning corpus, held-out evaluation, free/self-managed GPU runner or trained weights are verified. Scheduled readiness is not training.
- **Operations:** AppDeploy is ready with zero QA errors and no configured backend secrets; Render service inspection requires workspace selection and was not attempted. Daily development automation is periodic, not a 24/7 worker.
