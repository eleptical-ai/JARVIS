# JARVIS Security Notes

## Current verification snapshot — 2026-11-01 (automation audit)

- Current `main` head remains `2df5519d0af6d98d48772ca5cc3fef0c3e083736`. The latest observed main runs failed: live smoke [41227341668](https://github.com/vivekshende812/JARVIS/actions/runs/41227341668), continuous knowledge refresh [41216278603](https://github.com/vivekshende812/JARVIS/actions/runs/41216278603), and Eleptical CPU/readiness [41214881529](https://github.com/vivekshende812/JARVIS/actions/runs/41214881529). Job-step summaries were empty and job-log downloads returned 404 `BlobNotFound`; exact causes are unverified. Do not infer a code regression from these runs.
- Current-main `.github/workflows/live-cloud-smoke.yml` still runs `scripts/live_cloud_smoke.py` on schedule, manual dispatch, and selected pushes; the main-branch script still calls `/api/public-chat` after health checks. This automation did not initiate a hosted AI request. Keep the no-charge gate unmerged only as a review proposal until a human reviews it; do not enable its opt-in variable without independent no-charge/quota evidence.
- Draft [PR #55](https://github.com/vivekshende812/JARVIS/pull/55) is based on current main, 10 commits ahead / 0 behind at code head `b89fd917f6a13214d3d28b5b645473497a8f9ad9`. Its failed checks were rerun because the first attempt's log blobs were unavailable. On the rerun of that same code head: JARVIS suite [41168065227](https://github.com/vivekshende812/JARVIS/actions/runs/41168065227) passed **129 tests + 4 AI Council tests**; Python/Excel [41168065269](https://github.com/vivekshende812/JARVIS/actions/runs/41168065269) passed **47 tests**; Eleptical CPU [41168065243](https://github.com/vivekshende812/JARVIS/actions/runs/41168065243) passed **52 tests**. These are GitHub Actions results, not local runs or live inference.
- Security rerun [41168065200](https://github.com/vivekshende812/JARVIS/actions/runs/41168065200): Gitleaks passed; it scanned 814 commits and the working tree and reported no leaks. CodeQL analysis completed successfully in run [41168065200](https://github.com/vivekshende812/JARVIS/actions/runs/41168065200). However, GitHub code-scanning upload is unavailable because code scanning is not enabled for this private repository; SARIF remained on the ephemeral runner, so no persistent GitHub alert/report was created.
- The JARVIS suite log confirms all six `test_live_cloud_smoke` mocked tests passed, including default health-only behavior with exactly one `/api/health` call and no `/api/public-chat` call. This is mocked regression evidence only.
- AppDeploy `jarvis-zv7efv` reports ready at snapshot `1793378336287`, with zero frontend/network/backend QA errors. The backend secret list is empty. This is not proof of Render health or live AI inference.
- Render workspace listing returns `My Workspace`; no workspace was selected in this non-interactive run. Render service/deploy/log/health data remains unverified and no Render settings were changed.
- Accessible owner repositories remain `desktop-tutorial`, `Sigma-Web-Dev-course`, and `JARVIS`; no separate Eleptical repository was found. Eleptical remains within JARVIS. Its 52 CPU tests validate the existing pipeline; GPU training was skipped, reviewed/licensed fine-tuning data and a free GPU runner are not verified, and no trained weights are claimed.
- Published releases include a debug APK and unsigned Windows EXE with SHA-256 sidecars (release created 2026-10-28), plus an Eleptical retrieval/knowledge snapshot (2026-10-27). Physical-device validation and model-weight evidence remain absent.
- Existing daily development automation remains enabled; no duplicate schedule was created. Other monitors are separate. This periodic run is not a persistent 24/7 worker. No external Codex/Gemini CLI or coding-agent tool was exposed or invoked.

| Feature | Status | Remaining work | Evidence / risk | Next action |
|---|---|---|---|---|
| Live-smoke cost boundary | Implemented and test-verified on PR #55; not merged | Human review and merge approval | Main still has the unguarded chat workflow until change is merged | Review PR #55; leave opt-in unset |
| JARVIS regression suite | Verified on PR #55 code head | Re-run after later code changes | 129 + 4 tests passed in Actions | Keep required checks green |
| Python/Excel | Verified on PR #55 code head | Continue regression coverage | 47 tests passed | Monitor CI |
| Eleptical CPU evaluation | Verified on PR #55 code head | License review, held-out benchmark, free GPU runner | 52 CPU tests; GPU jobs skipped | Keep training gate closed |
| Security scans | Partially verified | Await CodeQL result | Gitleaks passed; CodeQL in progress | Inspect SARIF/results |
| Render deployment | Blocked | User must select workspace before service queries | No current deploy/log/health evidence | Re-audit after workspace access |
| Live AI inference | Blocked/unverified | Verify provider, model, billing and quota without charges | AppDeploy secrets empty; no hosted request by this run | Keep smoke chat disabled by default |
| Android/Windows E2E | Build artifacts exist; device validation not done | Test physical devices | Debug APK / unsigned EXE only | Validate target devices |
| Persistent 24/7 worker | Not deployed | Verify free always-on hosting and monitoring | Daily automation is periodic only | Do not claim 24/7 |


Updated: 1 November 2026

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
