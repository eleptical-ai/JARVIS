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


## Provider response-size hardening proposal — 2026-10-28

- Branch `security/bound-ai-provider-responses-2026-10-28` caps multi-model-router and direct cloud-gateway provider response reads at 2,000,000 bytes plus one sentinel byte, rejecting oversized responses before JSON parsing.
- A regression test verifies oversized bodies are rejected before JSON parsing. The existing router test module is already included in `.github/workflows/jarvis-tests.yml`.
- **CI verification:** GitHub Actions runs 345 (JARVIS tests), 409 (Python/Excel checks), and 73 (Eleptical CI) passed for commit `4284fef65d1c4cc90070f6ca7fabd307bc356c42`. This is CI verification, not a full production security review. The limit does not replace request timeouts, token limits, or upstream provider-side safeguards.


## Free-only provider eligibility

- When `JARVIS_AI_FREE_ONLY=true`, hosted providers must be explicitly listed in `JARVIS_FREE_TIER_PROVIDERS` (comma-separated provider names: `gemini,groq,openrouter,mistral`). The router also requires that the matching server-side API key be configured.
- This list is a deliberate operator assertion, not automatic verification. Before adding a provider, check its current terms, model eligibility, quota and billing settings in the provider account. Free-tier terms can change and a key does not imply a free quota.
- Local Ollama remains separately opt-in and only works when reachable from the JARVIS gateway host. No API key is sent to generated code or client-side assets.
- Regression tests use mocked providers and make no external provider requests. GitHub Actions passed on the code/test commit (JARVIS 126 + 4 tests; Python/Excel 45; Eleptical 41 CPU tests). Optional GPU training was skipped. Live inference remains unverified while AppDeploy's backend secret list is empty.
