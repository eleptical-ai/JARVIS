# JARVIS Completion Tasks

Last audited: 2026-10-28. This checklist records evidence-backed status only; it is not a claim that JARVIS is production-complete.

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


## Provider response-size hardening — 2026-10-28

- [x] Add a 2,000,000-byte maximum response body to both the multi-model router and direct cloud gateway provider adapter before JSON parsing.
- [x] Add a regression test for an oversized provider response; existing CI includes `test_jarvis_multi_model_router.py`.
- [x] GitHub Actions verification passed for commit `4284fef65d1c4cc90070f6ca7fabd307bc356c42`: JARVIS tests run 345, Python/Excel checks run 409, and Eleptical CI run 73. Production behavior and provider integration remain unverified.


## Free-tier routing eligibility gate — feature branch

- [x] Require an explicit `JARVIS_FREE_TIER_PROVIDERS` allowlist before hosted providers are selected when `JARVIS_AI_FREE_ONLY=true`; local Ollama remains separately opt-in via `JARVIS_OLLAMA_ENABLED=true`.
- [x] Add mocked regression tests for absent allowlist, allowlisted-provider selection, ignored unknown names, and Ollama-to-hosted fallback.
- [x] GitHub Actions verified code/test commit `39b2b5b03a970fa22bfed5eb7444397fa9e299fe`: [JARVIS tests run 40686126636](https://github.com/vivekshende812/JARVIS/actions/runs/40686126636) passed 126 + 4 AI Council tests; [Python/Excel run 40686126691](https://github.com/vivekshende812/JARVIS/actions/runs/40686126691) passed 45 tests; [Eleptical CI run 40686126634](https://github.com/vivekshende812/JARVIS/actions/runs/40686126634) passed 41 tests, with optional GPU jobs skipped. The later documentation-only head `ae86f144f90087f27d5297f39c3454ccfef1f519` also passed all three workflows (runs 40686191168, 40686191121, 40686191102).
- [ ] Verify the selected provider's current plan/model/quota in its own account settings before listing it; the router does not query billing or guarantee that a hosted tier remains free.
- [ ] Live provider inference remains blocked until server-side credentials and no-charge quota eligibility can be verified. AppDeploy currently reports no backend secrets.


- [x] Follow-up consistency fix: `jarvis_cloud.ai_is_configured()` now reuses the router's no-network configuration check, so health/config status does not report a hosted provider as usable when free-only mode excludes it. Regression coverage added to `test_cloud_gateway.py`.
- [x] Latest code/test commit `55f2da629c97b79ab8e0d9f07240df311a214882` passed all configured CI jobs: [JARVIS tests run 40686423621](https://github.com/vivekshende812/JARVIS/actions/runs/40686423621) passed 126 + 4 AI Council tests; [Python/Excel run 40686423708](https://github.com/vivekshende812/JARVIS/actions/runs/40686423708) passed 45 tests; [Eleptical CI run 40686423854](https://github.com/vivekshende812/JARVIS/actions/runs/40686423854) passed 41 CPU tests. Optional GPU training/readiness jobs were skipped; no model training occurred.
