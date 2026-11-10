# JARVIS Security Notes

Updated: 9 November 2026

This file records code-level hardening and remaining release risks. Passing automated tests is not a substitute for a full penetration test or a live deployment review.

## Current security verification — 2026-11-09

- [PR #68](https://github.com/vivekshende812/JARVIS/pull/68) is merged. The current main workflow runs health-only by default and the smoke script exits before chat unless `JARVIS_LIVE_CHAT_NO_CHARGE_CONFIRMED` is explicitly set to an accepted true value.
- Main smoke [run 42510641582](https://github.com/vivekshende812/JARVIS/actions/runs/42510641582) returned `/api/health` HTTP 200. The job log shows the confirmation variable empty, `SKIP AI chat`, and “live AI inference was not tested.” No hosted chat request was made by that run.
- The confirmation variable is operator attestation only; it does not prove billing eligibility or quota. Do not set it or run hosted AI requests until provider, account, model and quota have independently been verified as no-charge.
- [PR #69](https://github.com/vivekshende812/JARVIS/pull/69) is merged. On current main `c259937a7381886c7d50dec509926287609761d4`, JARVIS 147 + 4 AI Council tests, Python/Excel 49, Eleptical CPU 52, Gitleaks and CodeQL succeeded. The CPU workflow's 52 tests did not include the existing distributed-worker test module because it was omitted from the command.
- **Cross-platform manifest-path finding:** current `create_job` used POSIX `Path` checks only. On a POSIX coordinator, Windows drive prefixes and backslash-separated traversal are not interpreted as absolute paths/segments by `Path`; the guard therefore did not cover manifests that could later be consumed on Windows workers. Draft [PR #70](https://github.com/vivekshende812/JARVIS/pull/70), latest head `ce4f4b5b0446fb5703591b4720701177dc9d74e7`, adds `PureWindowsPath` checks, rejects backslashes and drive/UNC paths, and adds regression cases. It also adds the worker tests and missing worker/dataset-audit paths to Eleptical CI. [Eleptical CPU CI](https://github.com/vivekshende812/JARVIS/actions/runs/42561104124) passed 60 tests including all 8 worker tests; [Gitleaks](https://github.com/vivekshende812/JARVIS/actions/runs/42561104326) passed with no leaks. CodeQL is still running. The fix is not active on main until reviewed and merged.
- AppDeploy reports ready at snapshot `1793768717244`, with no frontend/network/backend QA errors and no backend secrets. This is not live-inference evidence. Render service logs and health remain unverified because no workspace was selected.
- Main branch protection is disabled (`protected=false`); no repository settings were changed.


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


## 10 November 2026 worker-registry hardening evidence

- PR #70 adds cross-platform manifest path checks using both POSIX and Windows path semantics. Its Eleptical suite passed 60 tests; Gitleaks found no leaks and CodeQL analysis completed successfully. CodeQL SARIF could not be uploaded because code scanning is not enabled/available for this private repository; the workflow retained the SARIF only on its ephemeral runner.
- Stacked draft PR #71 changes worker-registry persistence to a unique same-directory temporary file created with `mkstemp` (0600 on POSIX), flushes and fsyncs before atomic `os.replace`, and removes the temporary file on either outcome.
- PR #71's Eleptical CI passed 62 tests, including regression cases for private atomic writes and failed replacement preserving the existing registry. Gitleaks and CodeQL analysis both completed successfully on the code/test head in run `42754500118`; SARIF remains ephemeral because repository code-scanning upload is unavailable. Later documentation-only commits were not separately CI-tested.
- The registry remains a consent/metadata registry only. No volunteer worker, remote execution transport, task dispatch, dataset ingestion or training was activated.
- Current main's scheduled live smoke is health-only: latest run `42718616017` returned HTTP 200 and skipped AI chat because the no-charge confirmation variable was empty. This does not establish live provider inference.
- Main branch protection remains disabled (`protected=false`). Do not treat passing CI as branch protection or merge authorization.
- Main-branch [security run 42464195230](https://github.com/vivekshende812/JARVIS/actions/runs/42464195230) completed successfully on `c259937a7381886c7d50dec509926287609761d4`: Gitleaks reported no leaks; CodeQL completed Python, GitHub Actions, JavaScript and HTML analysis. SARIF remains ephemeral because repository code-scanning upload is unavailable.
