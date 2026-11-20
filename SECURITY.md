# JARVIS Security Notes

Updated: 19 November 2026

This file records code-level hardening and remaining release risks. Passing automated tests is not a substitute for a full penetration test or a live deployment review.

## Live-smoke cost boundary — 2026-11-19

- The GitHub live-smoke workflow (scheduled, push-triggered, and manually dispatched) is health-only. It runs `scripts/live_cloud_smoke.py` without forwarding repository variables or secrets that could enable live AI inference.
- The script's separate operator-run chat path remains opt-in when `JARVIS_LIVE_CHAT_NO_CHARGE_CONFIRMED` is set directly in the process environment. Do not use that path until the exact provider, account, model, quota, and billing terms have independently been verified as no-charge.
- A repository-level variable is not billing proof and must not be used to enable scheduled or push-triggered provider requests. A successful `/api/health` response does not prove AI chat works or that quota remains.
- Regression coverage verifies that the GitHub workflow does not inject the chat-confirmation variable. GitHub Actions smoke runs therefore cannot accidentally inherit an account-wide opt-in.
- Render service configuration, deployment commit, logs, and live AI inference still require separate verification through the owner's Render account. No provider key or secret should be posted in GitHub or chat.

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

- The live cloud AI provider/model/quota cause still needs live verification; health-only checks intentionally do not send provider requests.
- Public anonymous chat remains an intentional exposure when enabled; in-memory rate limiting is per process and is not a shared quota across multiple instances. The optional shared limiter remains under review in PR #91.
- Strict free-only provider billing attestation and additional client hardening remain under review in PR #90; do not assume those protections are active on `main` until the PR is merged and deployed.
- No full external penetration test has been performed.
- Real Android/Windows device validation and a production end-to-end security review are still required.
- The browser E2E test uses a fake local AI provider; it proves client/gateway wiring, not real-provider availability or model safety.

Report security issues privately to the repository owner. Do not publish live secrets, tokens, personal data, or exploit details in public issue reports.


## 30 October 2026 hardening update (historical proposal)

- The cloud gateway was updated on a review branch to default `JARVIS_PUBLIC_CHAT` to disabled when the environment variable is absent.
- The Render Blueprint explicitly sets `JARVIS_PUBLIC_CHAT=false` to prevent unauthenticated provider usage by default.
- Gateway responses add a restrictive Content Security Policy, frame denial, and a Permissions Policy, alongside existing no-sniff and no-referrer headers.
- Regression assertions cover the new response headers.
- Scheduled and pull-request CodeQL (security-extended, Python and JavaScript) and Gitleaks scans were added.

The CSP permits inline scripts/styles because the current UI bundles them in the HTML; moving them to nonce/hash-protected external assets remains a recommended follow-up.


- The web chat uses the authenticated `/api/chat` endpoint and the same session-only API-token field used by the document/tool panels; it does not call anonymous public chat.
- Authenticated API routes have a per-client, per-process request limit (120 requests per 60 seconds by default); multi-instance production still needs a shared edge/WAF limiter.
- The Windows local launcher generates a fresh random API token at each start instead of using a fixed known token.
- Gitleaks has exact-value allowlist entries only for synthetic redaction-test strings and old local-only placeholder values; no broad path exclusions are used.
