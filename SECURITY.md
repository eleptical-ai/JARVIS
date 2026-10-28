# JARVIS Security Notes

Updated: 28 October 2026

This file records code-level hardening and remaining release risks. Passing automated tests is not a substitute for a full penetration test or a live deployment review.

## Fixes merged into `main`

- **Public-chat calculator denial of service:** arithmetic evaluation now bounds intermediate integer growth; nested power towers are rejected quickly.
- **Public-chat rate limiting behind Render:** rate-limit keys use the trusted proxy's appended client address when `JARVIS_TRUSTED_PROXY_HOPS=1`; spoofed left-hand forwarded values are ignored.
- **Anonymous memory writes:** public chat does not write anonymous conversations to the shared persistent memory file.
- **Memory/job resource bounds:** memory writes are locked and job records are capped.
- **Request/body handling in the local core:** default bind address is loopback (`127.0.0.1`), request bodies are capped at 64 KB, malformed JSON returns a sanitized error, and permissive wildcard CORS has been replaced with a configurable local-origin allowlist.
- **Tool calculator:** removed `eval`; calculations use a bounded AST evaluator with a 4,096-bit intermediate limit, exponent limits, and an expression-complexity cap.
- **Regression tests:** new tests cover nested-power denial of service, request body limits, CORS preflights, and malformed input.

## Automated security workflow (feature branch)

Branch: `security/free-scanning-2026-10-28`. Workflow: `.github/workflows/security-checks.yml`. Secret-history scanning is separate in PR #28; this workflow does not run Gitleaks.

- Runs on pushes and pull requests to `main`, weekly, and manual dispatch.
- Uses pinned pip-audit and Bandit versions for installed-environment dependency auditing and high-severity/high-confidence Python static analysis.
- Requests only `contents: read`; summarizes findings without printing source snippets or secret values. Findings fail the workflow and must be triaged, not suppressed to obtain a green result.
- Initial run [40667460821](https://github.com/vivekshende812/JARVIS/actions/runs/40667460821) found no known vulnerabilities in the installed CI environment, but Bandit reported B324 at `jarvis_reverse_engineering.py:73`. MD5 is used only as a legacy compatibility fingerprint alongside SHA-256; commit [be200e4](https://github.com/vivekshende812/JARVIS/commit/be200e40a7759dff074b77117eda8586cc0d381a) marks it `usedforsecurity=False`, and [72a3bcd](https://github.com/vivekshende812/JARVIS/commit/72a3bcd4e8a9ef7efa572770f7fa6db8e9974457) adds regression assertions.
- Verified on documentation-only branch head `19efdf18a580761b9dbfd20ad7bf640524e358b4`: [security scan 40672535345](https://github.com/vivekshende812/JARVIS/actions/runs/40672535345) passed with **0 known vulnerabilities in the installed CI environment** and **0 Bandit findings at the configured high/high threshold**; [JARVIS tests 40672535243](https://github.com/vivekshende812/JARVIS/actions/runs/40672535243) passed (123 Python + 4 AI Council tests); [Python/Excel checks 40672535202](https://github.com/vivekshende812/JARVIS/actions/runs/40672535202) passed (44 tests plus compile/manifest checks); [Eleptical CI 40672535169](https://github.com/vivekshende812/JARVIS/actions/runs/40672535169) passed with GPU training skipped. The later documentation-only refresh is subject to the same CI workflows.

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
- The task engine is single-operator, not tenant-isolated or encrypted; generated code is not executed and true OS/container sandboxing is not yet provided.
- Memory remains file-based and is not production-ready for multi-user use.

Report security issues privately to the repository owner. Do not publish live secrets, tokens, personal data, or exploit details in public issue reports.
