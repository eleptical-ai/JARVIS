# JARVIS Security Notes

Updated: 29 October 2026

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


## Render build test isolation — follow-up pending CI

- The gateway's hybrid readiness check reads hosted provider-key environment variables when `AI_PROVIDER=hybrid`; setting only the module-level `AI_API_KEY` to empty is not enough to isolate tests running in a Render build environment.
- The gateway and hardening HTTP test fixtures now save/restore `AI_PROVIDER` and explicitly use `openai_compatible` with a fake test key. The missing-provider regression test simulates an unrelated hosted provider key in the environment and still expects the same 503 configuration error.
- No assertions were weakened. This follow-up is on `fix/render-test-isolation-2026-10-29`, stacked on draft PR #39. GitHub Actions passed on head `5fe4ba4f5e51f1429f4e12f53d17cedcebba0b34`: 123 JARVIS tests + 4 AI Council tests; 41 Eleptical CPU tests. The conditional task-engine step skipped because those files are absent from this checkout. PR #29 separately passes its task-engine suites (143 JARVIS tests + 4 AI Council tests on head `0a45dc01161e6ce3ce0f822c024e031c25d813b0`). The follow-up PR remains draft/unmerged.
- Render deployment logs and environment variables were not re-read because the connected Render tools require explicit workspace selection. No secrets were inspected or changed.
