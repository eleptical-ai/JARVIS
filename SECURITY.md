# JARVIS Security Notes

Updated: 25 October 2026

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


## Android offline model supply-chain integrity — 2026-11-07 (draft PR #67)

- The Qwen3 0.6B INT4 no-think model URL is pinned to immutable upstream Hugging Face revision `6aa2daf8aba4aa456797fb8040b36a3948bcfda7`, rather than the mutable `main` branch.
- The expected file size (347,251,840 bytes) and SHA-256 (`2df6821ec12702dafd33915e7a1a1adc7c4b053f3672fd9555dfaf3a114c4139`) are taken from the upstream Git LFS pointer at that revision.
- Before LiteRT-LM receives the model path, the app checks exact size and streams SHA-256 in 64 KiB chunks on the IO dispatcher. A mismatch deletes the downloaded file and prevents engine initialization.
- Five JVM regression cases cover valid content, same-size tampering, wrong size, malformed expected digest, and missing file. Android CI `testDebugUnitTest` passed; APK build, package/signature, ZIP integrity, and generated checksum-sidecar checks also passed in run [42337644849](https://github.com/vivekshende812/JARVIS/actions/runs/42337644849).
- Gitleaks passed in [42337644868](https://github.com/vivekshende812/JARVIS/actions/runs/42337644868); CodeQL was still running at the time of this note.
- Residual risk: the actual 347 MB model was not downloaded or hashed in this automation run, and no physical Android install or offline inference was performed. The validator's unit tests do not substitute for that device test. The debug APK has minSdk 24 and is incompatible with Android 5.1/API 22.
