# JARVIS Security Notes

Updated: 5 November 2026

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

## 4 November 2026 — proposed Eleptical dataset audit resource limits

The dataset-audit branch `security/eleptical-dataset-bounds-mainline-2026-11-04` adds a 50 MiB source cap, 80,000-byte bounded line reads, a 50,000 unique-example cap, capped diagnostics and provenance/license summaries, invalid UTF-8 rejection, and resolved-path checks that prevent the output files from overwriting the input dataset. The validator also rejects boolean values for the integer `min_examples` option.

**Status:** implemented and CI-tested in draft [PR #61](https://github.com/vivekshende812/JARVIS/pull/61), head `f1e6bf80fc63c4aac52f825d316189702349e2fb`. Eleptical CPU 60 tests passed [41769101577](https://github.com/vivekshende812/JARVIS/actions/runs/41769101577), Gitleaks passed in [41769101664](https://github.com/vivekshende812/JARVIS/actions/runs/41769101664), and CodeQL was still running at this update. The change is not active on `main` until reviewed and merged. It does not establish reviewed data, legal training permission, model training, or trained weights.

## 4 November 2026 — worker manifest and live-smoke review

- Draft PR #59 adds cross-platform worker-manifest path validation and passed 60 Eleptical CPU tests plus Gitleaks and CodeQL analysis. CodeQL SARIF was retained only on the ephemeral runner because repository code scanning is disabled; no persistent code-scanning report was created.
- Draft PR #57's health-only smoke guard passed JARVIS 147 + 4 AI Council tests, Python/Excel 49 tests, Eleptical 59 tests, Gitleaks and CodeQL analysis. The opt-in variable remains an operator attestation, not independent billing proof.
- Current `main` still runs a hosted `/api/public-chat` request in its scheduled smoke workflow. Run [41711437972](https://github.com/vivekshende812/JARVIS/actions/runs/41711437972) failed with HTTP 502 `AI_PROVIDER_ERROR_TimeoutError` after HTTP 200 health. Do not rerun the hosted request until no-charge eligibility and quota are independently verified.


## 5 November 2026 — dataset provenance and license consistency

- The dataset auditor previously removed exact duplicate prompt/response rows before collecting the provenance/license summary. That could omit a second source record, and could conceal that identical content appeared under conflicting license identifiers.
- PR #61 now records bounded provenance/license pairs from every validated source row, including exact duplicates, and rejects duplicate prompt/response content when the license identifier differs. It reports the validated source-row count separately from unique training examples.
- Regression coverage verifies preservation of an additional source record and rejection of conflicting licenses before output files are created. Code/test head `cb78be8931d6ee64eae421078f7d69e11731bc45`; Eleptical CPU 61 tests, JARVIS 146 + 4 AI Council, Python/Excel 49, and Gitleaks passed. CodeQL was still running at this update. The change is not active on main until PR #61 is reviewed and merged.
- Main live smoke [41908156313](https://github.com/vivekshende812/JARVIS/actions/runs/41908156313) returned health HTTP 200 but hosted chat HTTP 502 `AI_PROVIDER_HTTP_503` after three attempts. Do not rerun hosted chat without independent no-charge and quota verification. PR #57's health-only guard is not merged.
