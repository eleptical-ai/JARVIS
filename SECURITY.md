# JARVIS Security Notes

Updated: 31 October 2026

This file records code-level hardening and remaining release risks. Passing automated tests is not a substitute for a full penetration test or a live deployment review.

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

## Scheduled live-smoke cost boundary — 31 October 2026

- Current `main` (`2df5519d0af6d98d48772ca5cc3fef0c3e083736`) still runs `scripts/live_cloud_smoke.py` on schedule and relevant pushes; that main-branch script performs a real `/api/public-chat` request after health checks. The latest scheduled run [41110950690](https://github.com/vivekshende812/JARVIS/actions/runs/41110950690) failed. This automation did not initiate a hosted request.
- Draft [PR #55](https://github.com/vivekshende812/JARVIS/pull/55) ports the no-charge guard onto current main: health is checked first, and public AI chat is skipped unless repository variable `JARVIS_LIVE_CHAT_NO_CHARGE_CONFIRMED` is explicitly truthy. After opt-in, public-chat and AI configuration checks still apply.
- The variable is only an operator attestation. It does not prove that a provider/model is free or that quota remains; leave it unset until the account's current billing and quota are independently verified. PR #55 adds mocked tests for the default health-only path, opt-in, degraded output, transient retry, and non-transient failure. Its first current-main CI attempts failed without step summaries; job-log downloads returned 404 `BlobNotFound`. No test pass is established; do not call it verified until checks can be inspected or rerun successfully.
- PR #55 JARVIS/Python/Excel/Eleptical/security checks also failed on the first attempt; job step summaries were null and log downloads returned 404 `BlobNotFound`. The exact failure cause is unresolved, so no regression conclusion is drawn.
- PR #50's latest checkout lacks both optional SMS source and test files; its workflow conditionally skips their compile/test steps unless both are present. Its other latest CI checks succeeded, but this does not validate an SMS integration.
- The latest main Actions runs on 30 October failed across several workflows. The connected GitHub job-log endpoint returned 404 `BlobNotFound` and step summaries were unavailable, so the exact failure causes are unresolved. No assertions were weakened and no hosted AI request was initiated by this run.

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
