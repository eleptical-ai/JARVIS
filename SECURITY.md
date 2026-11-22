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


## GitHub Actions permission audit — 2026-11-21

- `.github/workflows/security.yml` runs CodeQL with `upload: never`; SARIF remains on the ephemeral runner and persistent GitHub code-scanning alerts are not published.
- The repository's GitHub code-scanning entitlement has not been verified. `upload: never` is an explicit workflow choice, not evidence that GitHub upload is unavailable.
- Because neither the Gitleaks nor CodeQL job uploads findings, the workflow does not need `security-events: write`. That write permission has been removed; the workflow retains read-only `contents: read` and `actions: read` permissions.
- If SARIF upload is enabled later, grant `security-events: write` only to the CodeQL job and only after verifying repository entitlement. Do not grant it to the Gitleaks job.


## Gitleaks image pin — 2026-11-22

- The security workflow pins both history and working-tree scans to `ghcr.io/gitleaks/gitleaks:v8.30.1@sha256:b109bc5f8f76a38196a3e413704fc5b9e3c32360bce4e4b603bd6f45b3721dbb` and explicitly selects `linux/amd64`, matching the GitHub-hosted Ubuntu runner used by this workflow.
- The version and platform-specific SHA-256 digest were checked against the [official Gitleaks container package](https://github.com/gitleaks/gitleaks/pkgs/container/gitleaks/). The mutable `:latest` tag is no longer used.
- When upgrading, verify the new release and platform digest from the upstream package page, update both references together, and keep the regression test in sync.


## Security workflow checkout pin — 2026-11-22

- Both security jobs use `actions/checkout` v7.0.1 pinned to the upstream release commit `3d3c42e5aac5ba805825da76410c181273ba90b1`, verified against the [official v7.0.1 tag](https://github.com/actions/checkout/tree/v7.0.1).
- Both steps set `persist-credentials: false`; the jobs do not need authenticated Git operations after checkout.
- The regression suite requires the same immutable checkout reference and credential-isolation setting in both jobs.
