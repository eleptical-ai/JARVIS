# JARVIS Security Notes

Updated: 30 October 2026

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


## Render test-environment isolation — PR #53

- Gateway and hardening loopback fixtures explicitly select `openai_compatible` with fake test keys and restore the original `AI_PROVIDER` after the suite. This prevents Render's inherited `AI_PROVIDER=hybrid` and provider-specific host keys from changing deterministic HTTP test expectations.
- A regression test supplies a host-like `GEMINI_API_KEY` while the fixture is in single-key mode and verifies that missing single-key configuration remains a 503. Existing assertions were retained.
- Render deployment build now runs syntax compilation only; unit suites run in GitHub Actions. This reduces coupling between deployment environment variables and tests. PR #53 CI passed on head `2d7ace63e22c1f29a47ba5782c3e1d7fa79408c6` (125 JARVIS + 4 AI Council tests; 44 Python/Excel tests; 52 Eleptical CPU tests). The task-engine conditional step skipped because files were absent. PR remains draft/unmerged; Render deployment behavior is not yet verified.
- Render logs/environment were not accessed because no workspace was selected. No provider secrets were read or changed, and no hosted request was initiated by this automation.
- Separate residual risk: the main live-smoke workflow still issues a real public-chat request on push/schedule. Draft PR #40 proposes an explicit no-charge gate but is not merged; quota eligibility must be verified before further live requests.
