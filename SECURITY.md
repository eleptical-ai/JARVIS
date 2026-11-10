## Verified audit addendum — 2026-11-10 (latest)

- Current main baseline: `c259937a7381886c7d50dec509926287609761d4`.
- No separate accessible Eleptical repository exists under the owner. Accessible repositories are `desktop-tutorial`, `Sigma-Web-Dev-course`, and `JARVIS`; continue inside JARVIS.
- Draft [PR #81](https://github.com/vivekshende812/JARVIS/pull/81) contains the multi-teacher hardening at implementation commit `5ed64aa4880c60829f5a78fffc4f0d2ce30eaf13` ; code was unchanged by the later audit-document-only commits. The last full CI run was on branch commit `b8d9a579c648d90f86e1ce721f484af96fb5ffdc`.. It bounds teacher iterator consumption to five, bounds prompts/answers, removes answer-length ranking, reports exact normalized-text agreement only, and requires provenance, an allow-listed SPDX license, explicit training permission, safety review, user approval, and secret/email/phone pattern checks.
- GitHub Actions on the current PR #81 head passed: [JARVIS tests](https://github.com/vivekshende812/JARVIS/actions/runs/42775651531) — 189 JARVIS tests, 4 AI Council tests, and 15 teacher-learning tests; [Python/Excel checks](https://github.com/vivekshende812/JARVIS/actions/runs/42775651797) — passed; [Eleptical CPU CI](https://github.com/vivekshende812/JARVIS/actions/runs/42775651592) — 52 tests passed. These are GitHub-hosted runs, not local test execution.
- [Security scan](https://github.com/vivekshende812/JARVIS/actions/runs/42775651892): Gitleaks and CodeQL analysis jobs both completed successfully. CodeQL alert contents were not separately reviewed; a green analysis job is not a claim that the repository has zero findings.
- Optional LoRA training and no-GPU readiness jobs were skipped. No reviewed training dataset or authorized free GPU was verified; no model weights were trained.
- PR #81 remains draft/open/unmerged and is stacked on PR #80's 41-commit branch history, with additional multi-teacher code and audit-document work. PR #80 is 41 commits ahead of main, and PR #79 is 34 commits ahead (PR #80 is 7 commits ahead of PR #79). Review dependency order; do not merge without explicit owner approval.
- 52 open PRs were inventoried for metadata, changed-file counts, ancestry and available Actions runs. Focused code/diff review covered #79–#81. One older failure was found on PR #45: its Python/Excel workflow failed at inline JavaScript syntax because that stale branch contains a literal escaped newline in web/index.html; that branch is 86 commits behind current main, where the corresponding file no longer contains that defect. Do not transplant a stale fix without rebasing/reviewing the branch.
- Open issues #15 (live provider verification) and #62 (consent-based device control) remain open.
- AppDeploy `jarvis-zv7efv` reports `ready`, but its backend secret list is empty; this is not live AI inference evidence. Render service/deploy/log health remains unverified because the connector requires the user to confirm a workspace before selection (available workspace shown as “My Workspace”).
- No connected Codex/Gemini CLI/local model runner was exposed. The existing daily JARVIS/Eleptical automation is enabled; it is periodic daily work, not a persistent 24/7 worker.
- No release-listing action was exposed by the connected GitHub tools in this run, so release assets were not re-audited. No production deployment, hosted model request, paid resource, or training run was initiated.
- This audit addendum is on PR #81's feature branch; main was not modified.

# JARVIS Security Notes

Updated: 25 October 2026

This file records code-level hardening and remaining release risks. Passing automated tests is not a substitute for a full penetration test or a live deployment review.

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
