# JARVIS Completion Tasks

## Latest audit — 2026-11-05

- [x] Current `main` remains `c73f05191434982d68f486380b7c5a598b714a5f`. Latest scheduled main Eleptical CI [41916325206](https://github.com/vivekshende812/JARVIS/actions/runs/41916325206) and knowledge refresh [41915396209](https://github.com/vivekshende812/JARVIS/actions/runs/41915396209) passed.
- [ ] Main live smoke [41908156313](https://github.com/vivekshende812/JARVIS/actions/runs/41908156313) failed after health returned HTTP 200; `/api/public-chat` returned HTTP 502 `AI_PROVIDER_HTTP_503` on all three attempts. The scheduled main workflow still sends a hosted request. Do not rerun it until provider/model no-charge eligibility and quota are independently verified.
- [x] PR #57 [health-only smoke guard](https://github.com/vivekshende812/JARVIS/pull/57), head `b407c76c3f1ea946fa972c0828fb2199c0a6ac64`, is 12 commits ahead / 0 behind main. JARVIS 147 + 4 AI Council, Python/Excel 49, Eleptical 59, Gitleaks and CodeQL analysis passed. It is open, non-draft, unreviewed and unmerged; the safety change is not active on main.
- [x] PR #61 [Eleptical dataset audit bounds](https://github.com/vivekshende812/JARVIS/pull/61), code/test head `cb78be8931d6ee64eae421078f7d69e11731bc45`, is 11 commits ahead / 0 behind main. The follow-up preserves all bounded provenance/license pairs across exact duplicate prompt/response rows and rejects duplicate content with conflicting license identifiers. Eleptical CI [41967317291](https://github.com/vivekshende812/JARVIS/actions/runs/41967317291) passed 61 tests; JARVIS [41967317293](https://github.com/vivekshende812/JARVIS/actions/runs/41967317293) passed 146 + 4 AI Council tests; Python/Excel [41967317292](https://github.com/vivekshende812/JARVIS/actions/runs/41967317292) passed 49 tests; Gitleaks [41967317289](https://github.com/vivekshende812/JARVIS/actions/runs/41967317289) passed with no leaks. CodeQL analysis was still running at this documentation update; SARIF upload is unavailable because repository code scanning is not enabled.
- [x] Task-engine positive conditional path remains verified on stacked PR #44: [run 40854335466](https://github.com/vivekshende812/JARVIS/actions/runs/40854335466) passed 150 JARVIS + 4 AI Council tests and executed task-engine, task-API, and worker suites. PR #44 is 38 commits ahead / 74 behind main and is not integrated; task-engine files remain absent from main.
- [ ] AppDeploy reports ready at snapshot `1793768717244`, with zero QA frontend/network/backend errors, but backend secret names remain empty; live AI inference is not verified. Render inspection remains blocked because a workspace must be explicitly confirmed before service/deploy/log calls.
- [ ] No separate Eleptical repository was found among the three accessible owner repositories. No reviewed licensed fine-tuning corpus, trained weights, free GPU runner, or held-out evaluation is verified.
- [ ] Client release assets remain the 28 October debug Android APK and unsigned Windows x64 EXE with SHA-256 sidecars; device tests remain unverified.


## Latest audit — 2026-11-04

- [x] Current `main` head is `c73f05191434982d68f486380b7c5a598b714a5f`. Scheduled Eleptical CPU CI [41719917635](https://github.com/vivekshende812/JARVIS/actions/runs/41719917635) and knowledge refresh [41719004191](https://github.com/vivekshende812/JARVIS/actions/runs/41719004191) passed on 2026-11-03.
- [ ] Main live smoke [41711437972](https://github.com/vivekshende812/JARVIS/actions/runs/41711437972) failed on 2026-11-03: health returned HTTP 200, but `/api/public-chat` returned HTTP 502 `AI_PROVIDER_ERROR_TimeoutError` after retries. The main workflow still initiates a hosted chat request; do not rerun or enable it without independently verified no-charge eligibility and quota.
- [x] Draft PR #57 [health-only smoke guard](https://github.com/vivekshende812/JARVIS/pull/57), head `b407c76c3f1ea946fa972c0828fb2199c0a6ac64`: JARVIS 147 + 4 AI Council tests [41574451589](https://github.com/vivekshende812/JARVIS/actions/runs/41574451589), Python/Excel 49 [41574451301](https://github.com/vivekshende812/JARVIS/actions/runs/41574451301), Eleptical 59 [41574451431](https://github.com/vivekshende812/JARVIS/actions/runs/41574451431), Gitleaks and CodeQL analysis [41574451419](https://github.com/vivekshende812/JARVIS/actions/runs/41574451419) passed. CodeQL SARIF remained on the ephemeral runner because repository code scanning is disabled; no persistent alert report was uploaded.
- [x] Draft PR #59 [cross-platform worker-manifest path hardening](https://github.com/vivekshende812/JARVIS/pull/59), stacked on PR #57: Eleptical CPU 60 tests [41574468011](https://github.com/vivekshende812/JARVIS/actions/runs/41574468011); Gitleaks and CodeQL analysis [41574468019](https://github.com/vivekshende812/JARVIS/actions/runs/41574468019) passed. It is not active on `main`.
- [x] Draft PR #61 [dataset audit resource bounds](https://github.com/vivekshende812/JARVIS/pull/61), current-main base `c73f0519`, head `f1e6bf80fc63c4aac52f825d316189702349e2fb`: Eleptical CPU 60 tests [41769101577](https://github.com/vivekshende812/JARVIS/actions/runs/41769101577), JARVIS 146 + 4 AI Council tests [41769101659](https://github.com/vivekshende812/JARVIS/actions/runs/41769101659), Python/Excel 49 [41769101615](https://github.com/vivekshende812/JARVIS/actions/runs/41769101615), and Gitleaks passed in [41769101664](https://github.com/vivekshende812/JARVIS/actions/runs/41769101664). CodeQL was still running at this documentation update. The dataset audit adds 50 MiB / 80,000-byte / 50,000-example bounds, capped diagnostics and provenance summaries, invalid UTF-8 rejection, output-overwrite protection, and boolean-`min_examples` rejection. PR remains draft/unmerged.
- [x] Task-engine positive conditional path verified in stacked PR #44: [JARVIS run 40854335466](https://github.com/vivekshende812/JARVIS/actions/runs/40854335466) passed 150 JARVIS tests + 4 AI Council tests, including `test_jarvis_task_engine`, `test_jarvis_task_api`, and `test_jarvis_task_worker`. This is branch CI evidence, not a merge to `main`.
- [ ] AppDeploy reports ready at snapshot `1793756056608` with no QA frontend/network/backend errors, but backend secret names are empty; live AI inference is not verified. Render inspection remains blocked until a workspace is selected; no workspace was selected in this non-interactive run.
- [ ] No separate Eleptical repository was found among the three owner repositories. The 30-row starter JSONL has no per-row provenance/license fields and is not an approved training corpus. Model-source metadata says weights were not downloaded; no trained weights, reviewed corpus, free GPU runner, or held-out evaluation is verified.

## 4 November 2026 — Eleptical dataset audit resource bounds (verified in PR #61)

- [x] Port the resource-bounded dataset auditor to branch `security/eleptical-dataset-bounds-mainline-2026-11-04`: source cap 50 MiB, bounded 80,000-byte line reads/draining, 50,000 unique-example cap, at most 20 diagnostics, provenance/license field limits, at most 1,000 provenance/license summary pairs, invalid UTF-8 rejection, and source-overwrite protection.
- [x] Add regression coverage, including rejection of boolean `min_examples` values. Eleptical CI passed 60 tests on PR #61 head [41769101577](https://github.com/vivekshende812/JARVIS/actions/runs/41769101577).
- [x] Ensure both `eleptical_dataset_audit.py` and `tests/test_eleptical_dataset_audit.py` trigger Eleptical CI on push and pull request.
- [ ] Keep fine-tuning gated: no reviewed licensed training corpus, free/self-managed GPU runner, trained weights, or held-out evaluation is verified by this change. Dataset auditing does not train a model.

## P0 — Release blockers

- [ ] **Live AI provider configuration and inference** — GitHub issue #15 remains open. AppDeploy app `jarvis-zv7efv` is reported ready, but its backend secret list is empty. The prior secure-entry request expired; no provider key is bound and live inference has not been verified. Configure a valid server-side provider through the host's secure secret workflow, then verify a non-empty live answer and safe failover. Do not put keys in Git or chat.
- [ ] **Live deployment/API smoke tests** — Verify current deployed commit/config, health endpoint, authenticated routes, public-chat rate limits, tools, document extraction, and actual AI chat. Keep health success distinct from provider inference success.
- [ ] **Client end-to-end validation** — APK is a debug build and EXE is unsigned; test on real Android/Windows devices before calling either production-ready.
- [ ] **Security review completion** — Current review is partial. Run dependency and static checks available in CI; record findings, remediation, and residual risk.

## P1 — Core product reliability

- [ ] Verify provider routing/fallback against a real configured provider and a safe simulated provider failure.
- [ ] Bound and test request costs, output sizes, retries, timeouts, rate limits, and concurrent task/resource use.
- [ ] Verify authentication/authorization for every protected API route and tool execution path.
- [ ] Verify tenant isolation before enabling multi-user memory or document storage.
- [ ] Test prompt-injection resistance and least-privilege tool scopes.
- [ ] Verify file validation and bounded parsing for uploaded PDF/image/archive/APK samples; document OCR limitations.
- [ ] Add/verify cancellation, resumability, idempotency, and durable task status for multi-step jobs where supported.
- [ ] Verify deployment health checks, rollback steps, and configuration drift detection.

## P2 — Integrations and platform validation

- [ ] Verify Google Drive integration only if implemented and user-authorized; otherwise mark planned.
- [ ] Verify email/calendar integrations only with documented OAuth scopes and explicit user consent.
- [ ] Replace Excel manifest placeholders for the real deployment origin and test add-in sideloading.
- [ ] Verify browser UI and tool endpoints end-to-end against the deployed service.
- [ ] Verify local Ollama fallback on supported hardware; document model RAM/disk requirements and do not download large models automatically.
- [ ] Review plugin registry entries and ensure planned integrations are not presented as connected features.
- [ ] Verify reverse-engineering and reverse-engagement routes on deployment; keep file triage static-only and engagement suggestion-only unless separately authorized and safely implemented.
- [ ] Check Linux/macOS/iOS feasibility against available toolchains; do not claim builds without CI evidence.

## P3 — Training and advanced roadmap

- [x] Add a daily Eleptical training-readiness schedule in `.github/workflows/eleptical.yml` (09:30 UTC / 15:00 India time). The CPU readiness job runs on schedule; actual fine-tuning is gated by repository Variables `ELEPTICAL_AUTO_TRAINING=true`, `ELEPTICAL_DATASET_REVIEWED=true`, and `ELEPTICAL_FREE_GPU_RUNNER_CONFIRMED=true`. Commit: `d9b76e385e2ccf1b4c4567fab97e97e0b2f421cb`. Workflow execution has not yet been verified after this change.
- [x] Harden the training gate so manual dispatch cannot bypass `ELEPTICAL_DATASET_REVIEWED=true` and `ELEPTICAL_FREE_GPU_RUNNER_CONFIRMED=true`; scheduled training additionally requires `ELEPTICAL_AUTO_TRAINING=true`. Commit: `491209e1778b42b0a022f0cb35e6dc093ed001eb`. Workflow syntax/CI execution is not yet verified for this commit.
- [ ] Configure and verify a self-managed/free GPU runner; no GPU has been provisioned and no paid compute is authorized.
- [ ] Prepare a reviewed, licensed JSONL training dataset on that runner at `data/eleptical-reviewed.jsonl` (or configure `ELEPTICAL_DATASET_PATH`); verify examples, provenance, and held-out split before enabling fine-tuning.
- [ ] Only enable automatic fine-tuning after the dataset and free/self-managed GPU are confirmed. The workflow will skip training unless all three repository Variables above are explicitly set to `true`.
- [ ] Verify training artifacts and held-out evaluation before claiming any model training is complete.
- [ ] Expand retrieval corpus only with provenance, license review, bounded collection, and reproducible checksums.
- [ ] Implement additional platform integrations one at a time with official APIs, permissions, tests, and documented limitations.

## Verified baseline at audit

- Repository: `vivekshende812/JARVIS`, private, default branch `main`; authenticated GitHub integration reports admin/push access.
- Latest commit observed: `5a57330821a03ac76bfb39947f3258a550a4a3a2` — “Keep verified release workflow green when legacy assets are absent” (2026-10-28).
- `README.md` and `ROADMAP.md` exist on main. `TASKS.md` was missing at this audit.
- Latest open issue found: #15, live hybrid AI provider configuration and chat verification.
- Open pull requests found include #25 (Claude review safety tests), #23 (multi-server deployment plan), #20 (AppDeploy companion parity documentation), and #19 (AI ecosystem registry). Review status and CI before merge; do not merge automatically without validating their current state.
- AppDeploy app `jarvis-zv7efv` status returned “ready” at snapshot `1793158371568`, with no frontend/network/backend QA errors in that snapshot. This is not proof of live provider inference.
- AppDeploy backend secret list returned empty. A previous secure key-entry ID was expired; it was not reused.
- Prior reported CI baseline: 123 Python tests plus 4 AI Council tests, and successful client build workflow. Re-check latest runs before relying on those results.
- Release artifacts previously published: Android debug APK and unsigned Windows EXE with SHA-256 sidecars. Physical-device validation remains unverified.
- Security audit is partial; Eleptical retrieval/indexing is not model training, and no trained weights are verified.

## Execution rules

1. Re-audit current main branch, open issues/PRs, recent Actions, release assets, and deployment before each batch.
2. Choose the highest-priority safe task that can be completed with currently connected tools.
3. Inspect diffs, make a small bounded change, add regression coverage, run relevant tests, and record actual results.
4. Commit only related changes. Do not force-push, delete user data, merge unreviewed work, change permissions, incur charges, or enable paid services without required authorization.
5. If a task requires credentials, a hosting dashboard, device access, external approval, or unavailable infrastructure, document the blocker and continue with independent work.
6. Never expose secrets, fabricate test results, or mark features complete without evidence.
7. Update this checklist and the roadmap as evidence changes. Report commit IDs, workflow links, verified outcomes, blockers, and a completion percentage only when calculated from explicitly defined verified checklist items.


## YouTube-derived learning for JARVIS / Eleptical

- [x] Document a rights-aware workflow for video-derived retrieval and model training in [docs/YOUTUBE_TRAINING_PIPELINE.md](docs/YOUTUBE_TRAINING_PIPELINE.md). Commit: b870ee829a430ef9a0882786cbd68485cd30d74a.
- [ ] Select videos whose rights holders have authorized the intended retrieval/training use; record permission and license evidence.
- [ ] Provide creator-owned or otherwise authorized transcript/caption files; do not scrape YouTube or bypass access controls.
- [ ] Review transcript-derived facts, create attributed retrieval records, and link answers to original video timestamps.
- [ ] Prepare human-reviewed prompt/response JSONL with provenance and license fields; pass the dataset audit.
- [ ] Verify free/self-managed GPU runner and gated LoRA training; evaluate held-out questions before claiming training completion.

**Important:** no YouTube videos have been ingested and no Eleptical model weights have been trained by this documentation change. The pipeline remains blocked on authorized source material, reviewed dataset, and verified GPU infrastructure.


### Implementation update — 2026-10-29

- [x] Add `youtube_transcript_ingest.py`: imports only local transcript files, validates a reviewed source manifest, requires `rights_verified=true`, approved review status, retrieval-use permission, records attribution and SHA-256, and emits retrieval JSONL. Commit: de80c74226db2122f7ecdc2b3929c8132f4344b6.
- [x] Add importer regression tests for approved imports, permission rejection, pending-review rejection, missing retrieval permission, and invalid URLs. Commit: 533a913b6e54001b3c104e263ae16fe08b5d1e85.
- [x] Add the importer and tests to Eleptical CI. Commit: 2fa220c3c8515c119e1e742b65d8fa5aeef361df.
- [x] Document ingestion and SQLite retrieval-index commands. Commit: b5e11b4324c097c687cee68eb9db8c4faba5f276.
- [ ] Verify the workflow run and fix any test or YAML failures.
- [ ] Ingest a real creator-authorized transcript and verify retrieval returns the expected source URL and license.
- [ ] Create reviewed Q&A examples manually; do not automatically convert transcript text into synthetic ground-truth answers.
- [ ] Confirm GPU runner availability and run gated LoRA training only after source review, dataset audit, and held-out evaluation plan are complete.

The implementation currently provides a guarded local-transcript-to-retrieval-data path. It does not scrape YouTube, download video/audio, fetch public transcripts, create fine-tuning examples, or train weights. No live source ingestion, successful CI run for these new changes, or model evaluation is claimed yet.


- [x] GitHub Actions Eleptical CI verified on commit `d4d481881439374d61a6000a5a171e289ad5016d`: the **Unit tests (cloud CPU runner)** job completed successfully, including `tests.test_youtube_transcript_ingest`. Run: https://github.com/vivekshende812/JARVIS/actions/runs/40902099397. This verifies the CI test job, not live YouTube ingestion, GPU training, or model quality.
- [ ] Check the remaining workflow run conclusion and separately repair the unrelated JARVIS Python/Excel workflow failure: its log shows the existing “Check JARVIS web inline JavaScript syntax” step failed before unit tests ran. Run: https://github.com/vivekshende812/JARVIS/actions/runs/40902071563.


### Video learning implementation — 2026-10-29

- [x] Add original, concise neural-network study notes tied to the selected 3Blue1Brown video in `data/learning/neural_networks_intro.jsonl`. Commit: `a961f449ef83d0f0569d5f80a723585dbd87be23`.
- [x] Add a regression test that indexes the note into a temporary SQLite FTS index and retrieves it with source attribution. Commit: `660958d990e2e30d0235219c4aa30c952fceacdf`.
- [x] Add the test and learning-data path to Eleptical CI filters and test command. Commit: `47f73fe23a47088171ed2530ee6f8d50fd775d65`.
- [x] Document the starter note and local indexing/search commands. Commit: `55dc78285d2129e561d0555e4bbe033451de0eb2`.
- [ ] Verify the newest CI run and repair any failures.
- [ ] Process an authorized creator-provided transcript and validate transcript-level retrieval.
- [ ] Fine-tune only after rights review, a human-reviewed dataset, a verified GPU runner, and held-out evaluation.

The starter note is an original summary for retrieval, not a downloaded video or transcript. It does not prove that JARVIS played the video, and it is not used as fine-tuning data. No model weights have been trained.


### Wikipedia knowledge source — 2026-10-29

- [x] Add `wikipedia_knowledge_ingest.py`, a bounded MediaWiki REST API topic search/article importer that emits attributed JSONL records marked retrieval-only (commit `0053a5966fade6beed7497793ec3649b77410890`).
- [x] Add mocked unit tests for topic encoding/result caps, attribution/license metadata, JSONL output, and language validation (commit `8a6ea39a483ec3d377e3fd2f8ac1c00565bf41bc`).
- [x] Document English/Hindi starter commands and SQLite indexing/search workflow (commit `92fffcc75ff8a6b2f25483e362d141ed1d9f5a71`).
- [x] Add `tests.test_wikipedia_knowledge_ingest` to the Eleptical CPU test command and add its script/test paths to push and pull-request filters (commits `f6c8d2bc4072c08a94661555dec68044e4c2ccc5` and `bd0e36429514f5b424d1697025968cd19364b871`). A new CI run must still be checked.
- [ ] Execute a small live API ingestion, inspect returned article text and license/attribution, index it, and verify a search result with source URL.
- [ ] Add a reviewed factuality benchmark before using Wikipedia-derived material for user-facing answers. Wikipedia records remain retrieval-only and are not a fine-tuning dataset.

The importer has been committed, but no live Wikipedia article has yet been fetched or indexed by this session, and no model weights were trained.


### Continuous knowledge refresh automation — 2026-10-29

- [x] Add `.github/workflows/continuous-knowledge-refresh.yml`: daily scheduled bounded Wikipedia refresh for English and Hindi, manual workflow dispatch, SQLite indexing, retrieval smoke checks, and 14-day JSONL/index artifacts (commit `9a9d46ac5a558733c6ae46baafaff3d1c948bdec`; workflow-expression/smoke-test fix commit `b174017907a24cb3490355b2471cc60364ba701c`).
- [x] Add a scheduled YouTube-transcript job that processes only local `.vtt`/`.srt`/`.txt` files paired with reviewed `.manifest.json` files under `data/authorized_transcripts/`; it does not scrape or download YouTube (same workflow).
- [x] Add Wikipedia tests to Eleptical CI for pushes and pull requests (commit `bd0e36429514f5b424d1697025968cd19364b871`).
- [x] Verify Eleptical CI and the first scheduled knowledge-refresh workflow run. Eleptical CI passed on commit `d0abf206e15f08bfe94da3ed71673167c85f3d03`: https://github.com/vivekshende812/JARVIS/actions/runs/40907435813. Full JARVIS tests passed: https://github.com/vivekshende812/JARVIS/actions/runs/40907435793. Knowledge refresh passed: https://github.com/vivekshende812/JARVIS/actions/runs/40907435614.
- [ ] Run a live small Wikipedia ingestion and review real returned license metadata, article text quality, and attribution. Current importer uses a generic CC BY-SA statement; production hardening should prefer the exact license metadata returned by the API.
- [x] Persist the latest English/Hindi JSONL snapshots on the dedicated `knowledge-snapshots` branch; first successful snapshot commit `47f8a21` contains the latest source records. Each scheduled run replaces the snapshot files rather than growing an unlimited corpus.
- [ ] Integrate the snapshot branch or generated SQLite index into the deployed JARVIS retrieval service. AppDeploy update was not performed because the current daily Free-tier credit balance is below the deployment minimum; live chat does not yet consume these snapshots.
- [ ] Add approved creator-owned/authorized transcript files and verify end-to-end retrieval with source attribution.
- [ ] Build a human-reviewed, license-cleared fine-tuning dataset, verify free/self-managed GPU capacity, run gated training, and report held-out evaluation before claiming model training.

**Status boundary:** scheduled automation and one live Wikipedia fetch/index run are verified; six records (three English and three Hindi) were persisted with canonical article URLs and API-returned license metadata. The run indexed 231 chunks and confirmed source-backed retrieval in both languages. YouTube transcript import found zero approved local transcripts. Live AppDeploy integration and actual fine-tuning remain unverified; no model weights are claimed as trained.
