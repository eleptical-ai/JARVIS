# JARVIS Security Notes

Updated: 25 October 2026

This file records code-level hardening and remaining release risks. Passing automated tests is not a substitute for a full penetration test or a live deployment review.

## Current mainline audit — 2026-11-27

Audit baseline: `main` at `dd3fe44afd9fa5a3d10fef12b332baa0e600628d`. The following findings were rechecked against repository files and live PR metadata during this audit.

### Security workflow on main

- `.github/workflows/security.yml` currently grants workflow-wide `security-events: write`, although CodeQL uses `upload: never` and saves SARIF locally. Gitleaks does not publish code-scanning alerts. The excess permission and local-only alert limitation are still present on main.
- Gitleaks is invoked with the mutable `ghcr.io/gitleaks/gitleaks:latest` image and workflow actions use version tags such as `actions/checkout@v4`. These references are not immutable pins.
- [PR #94](https://github.com/eleptical-ai/JARVIS/pull/94) proposes least-privilege workflow permissions and immutable scanner/action pins. It is open and unmerged; do not treat its changes as active on main.

### Live smoke and billing boundary

- `.github/workflows/live-cloud-smoke.yml` passes the repository variable `JARVIS_LIVE_CHAT_NO_CHARGE_CONFIRMED` into the smoke script. The script defaults to health-only and skips chat unless that value is truthy; the optional chat branch calls the public-chat endpoint and may consume quota or incur charges.
- This variable is an operator attestation, not proof that a provider/model/account is free. Keep it unset unless billing eligibility, quotas, and auto-recharge are independently confirmed.
- [PR #93](https://github.com/eleptical-ai/JARVIS/pull/93) proposes removing repository-variable access from scheduled/push/manual smoke runs so they remain health-only. It is open and unmerged.

### Security audit PR status

- Original [PR #88](https://github.com/eleptical-ai/JARVIS/pull/88) (shared rate limiting and repository hygiene) remains open and conflicting. Its current-main refresh is [PR #91](https://github.com/eleptical-ai/JARVIS/pull/91).
- Original [PR #89](https://github.com/eleptical-ai/JARVIS/pull/89) (Security Audit Mode and free-only guards) remains open, draft, and conflicting. Its current-main refresh is [PR #90](https://github.com/eleptical-ai/JARVIS/pull/90).
- [PR #92](https://github.com/eleptical-ai/JARVIS/pull/92) fixes canonical repository links and the manual-review workflow guard.
- [PR #95](https://github.com/eleptical-ai/JARVIS/pull/95) isolates the GitHub write token from public knowledge collection.
- [PR #96](https://github.com/eleptical-ai/JARVIS/pull/96) adds heuristic credential redaction to collected documentation.
- PRs #90–#96 are all open and unmerged in the latest PR metadata. Their proposals are not active on main until reviewed, merged, and deployed where applicable.

### Repository protection and production deployment

- The last successful branch-protection inspection (26 November 2026) reported main as unprotected with required checks disabled. The GitHub API returned 403 for branch-protection/ruleset reads during the 27 November audit, so this setting could not be freshly reconfirmed. An owner should verify and configure required checks in repository settings; this documentation change does not modify protection.
- Render's service configuration currently reports the JARVIS Cloud service plan as `free`, auto-deploy on main, and the repository URL `https://github.com/vivekshende812/JARVIS`. The old URL resolves to the canonical repository identity. The service's `buildPlan` field separately reports `starter`; the API field semantics are unclear, so confirm billing details in the Render dashboard.
- The latest deployment record retrieved during this audit is live on commit `c259937a7381886c7d50dec509926287609761d4` (8 November), 11 commits behind audited main. Do not infer that main or a merged PR has reached production.
- The live health endpoint and real AI chat/failover could not be directly verified from this audit environment. The health-only smoke workflow is evidence of gateway reachability only; it does not prove provider inference.

This audit section supersedes older status snapshots below where dates, PR numbers, workflow status, or deployment state conflict. Historical notes are retained for context.

## Live-smoke cost boundary — 2026-11-08

- Current `main` still allows the scheduled smoke script to call `/api/public-chat` after a successful health response. This remains a release risk until [PR #68](https://github.com/vivekshende812/JARVIS/pull/68) is reviewed and merged.
- PR #68 makes the default path health-only and adds mocked regression coverage proving that the default path makes only one `/api/health` request. The PR is draft and not merged. Its current code/test checks passed as detailed below, while CodeQL is still in progress; the change is not mainline protection.
- `JARVIS_LIVE_CHAT_NO_CHARGE_CONFIRMED` is only an operator attestation. It does not prove billing eligibility or quota. Keep it unset unless provider, account, model and quota have independently been verified as no-charge. Never infer no-charge status from a successful health response or an AppDeploy-ready status.
- The latest main smoke [run 42401039719](https://github.com/vivekshende812/JARVIS/actions/runs/42401039719) timed out while reading `/api/health` after 90 seconds. The job log shows no subsequent `/api/public-chat` call. This is a health reachability/startup timeout, not a confirmed provider error.
- AppDeploy currently reports no backend secrets; no live inference was verified. Render service logs/health remain unverified because no workspace was selected for this non-interactive audit.
- Main branch protection is disabled (`protected=false`); no repository settings were changed in this run.

- Follow-up CI on PR head `20222857d2c952c8c1f80f99043fc3628d9124c0`: JARVIS 147 + 4 AI Council tests, Python/Excel 49 tests, and Eleptical CPU 52 tests passed. Gitleaks reported no leaks in history or working tree. CodeQL was still in progress at last check; the security workflow is not fully complete until that job finishes.

## Fixes merged into `main`

- **Public-chat calculator denial of service:** arithmetic evaluation now bounds intermediate integer growth; nested power towers are rejected quickly.
- **Public-chat rate limiting behind Render:** rate-limit keys use the trusted proxy's appended client address when `JARVIS_TRUSTED_PROXY_HOPS=1`; spoofed left-hand forwarded values are ignored.
- **Anonymous memory writes:** public chat does not write anonymous conversations to the shared persistent memory file.
- **Memory/job resource bounds:** memory writes are locked and job records are capped.
- **Request/body handling in the local core:** default bind address is loopback (`127.0.0.1`), request bodies are capped at 64 KB, malformed JSON returns a sanitized error, and permissive wildcard CORS has been replaced with a configurable local-origin allowlist.
- **Tool calculator:** removed `eval`; calculations use a bounded AST evaluator with a 4,096-bit intermediate limit, exponent limits, and an expression-complexity cap.
- **Regression tests:** new tests cover nested-power denial of service, request body limits, CORS preflights, and malformed input.

## Security defaults and deployment checks

- Keep `JARVIS_API_TOKEN` and AI provider keys in the hosting provider's secret store. Never commit them or place them in frontend code.
- Use `JARVIS_PUBLIC_CHAT=false` if public anonymous chat is not required. If it is enabled, retain strict per-client limits and monitor provider quotas.
- Keep `JARVIS_SAFE_MODE=true`. Treat language-model output and uploaded documents as untrusted input; do not allow the model to bypass tool-specific approval checks.
- Keep the local core bound to loopback unless remote access is deliberately configured behind authentication and a firewall.
- Configure `JARVIS_LOCAL_ALLOWED_ORIGINS` explicitly for a local UI that needs cross-origin API access. Do not set it to `*`.
- Verify the live Render deployment is running the intended commit and that health, authenticated chat, public-chat limits, and real-provider failover behave as expected.

## Remaining risks / not yet verified

- The live cloud AI smoke workflow has failed in previous runs; the exact provider/model/quota cause still needs live verification.
- Public anonymous chat remains an intentional exposure when enabled; in-memory rate limiting is per process and is not a shared quota across multiple instances.
- No full external penetration test has been performed.
- Real Android/Windows device validation and a production end-to-end security review are still required.
- The browser E2E test uses a fake local AI provider; it proves client/gateway wiring, not real-provider availability or model safety.

Report security issues privately to the repository owner. Do not publish live secrets, tokens, personal data, or exploit details in public issue reports.


## 30 October 2026 hardening update (proposed in security/hardening-2026-10)

- The cloud gateway now defaults `JARVIS_PUBLIC_CHAT` to disabled when the environment variable is absent.
- The Render Blueprint explicitly sets `JARVIS_PUBLIC_CHAT=false` to prevent unauthenticated provider usage by default.
- Gateway responses add a restrictive Content Security Policy, frame denial, and a Permissions Policy, alongside existing no-sniff and no-referrer headers.
- Added regression assertions for the new response headers.
- Added scheduled and pull-request CodeQL (security-extended, Python and JavaScript) and Gitleaks scans.

These changes are on a review branch and are not active in the production deployment until merged and deployed. The CSP permits inline scripts/styles because the current UI bundles them in the HTML; moving them to nonce/hash-protected external assets remains a recommended follow-up.


- The web chat now uses the authenticated `/api/chat` endpoint and the same session-only API-token field used by the document/tool panels; it no longer calls anonymous public chat.
- Authenticated API routes now have a per-client, per-process request limit (120 requests per 60 seconds by default); multi-instance production still needs a shared edge/WAF limiter.
- The Windows local launcher generates a fresh random API token at each start instead of using a fixed known token.
- Gitleaks has exact-value allowlist entries only for synthetic redaction-test strings and old local-only placeholder values; no broad path exclusions are used.
