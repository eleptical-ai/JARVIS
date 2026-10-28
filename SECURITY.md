# JARVIS Security Notes

Updated: 28 October 2026

This file records code-level hardening and remaining release risks. Passing automated tests is not a substitute for a full penetration test or a live deployment review.

## Security defaults

- Keep `JARVIS_API_TOKEN` and AI provider keys in the hosting provider's secret store. Never commit them or place them in frontend code.
- The local Windows launcher now generates a fresh cryptographically random `JARVIS_API_TOKEN` each time it starts, instead of using a predictable placeholder. The token is displayed in that local terminal so it can be entered into the protected-tools UI; do not share terminal screenshots or logs containing it.
- The local launcher binds to `127.0.0.1`, disables anonymous public chat, and uses a local Ollama endpoint.
- Keep `JARVIS_PUBLIC_CHAT=false` if public anonymous chat is not required. If enabled in cloud hosting, retain strict per-client limits and monitor provider quotas. The Render blueprint currently enables public chat intentionally; it remains an unauthenticated, rate-limited endpoint and can consume configured provider quota.
- Keep `JARVIS_SAFE_MODE=true`. Treat language-model output and uploaded documents as untrusted input; do not allow the model to bypass tool-specific approval checks.
- Keep the local core bound to loopback unless remote access is deliberately configured behind authentication and a firewall.
- Configure `CORS_ALLOWED_ORIGINS` to exact trusted origins. Do not set it to `*`.
- `.gitignore` now excludes common local environment files, credentials, private keys, local memory, generated model weights, caches, and build outputs. Git ignore rules do not remove files that were already committed.
- `.env.example` contains placeholders only. Never place actual credentials in that file.

## API key and secret incident response

1. If a real credential is suspected in source or Git history, do not copy it into chat, an issue, a commit, or logs.
2. Revoke or rotate the credential in the provider's own dashboard immediately; deleting the latest file does not invalidate a leaked key or remove old Git history.
3. Check Git history and CI logs with an approved secret scanner. A source scan does not prove that encrypted GitHub Actions secrets or live hosting variables are safe.
4. Rewrite shared Git history only with explicit owner approval and a coordinated recovery plan.
5. Report security issues privately to the repository owner. Do not publish live secrets, tokens, personal data, or exploit details in public issue reports.

## Remaining risks / not yet verified

- The live cloud AI smoke workflow has failed in previous runs; the exact provider/model/quota cause still needs live verification.
- Public anonymous chat remains an intentional exposure when enabled; in-memory rate limiting is per process and is not a shared quota across multiple instances.
- A complete Git-history secret scan and a live hosting-secret audit have not yet been verified. GitHub encrypted secret values cannot be read through repository source access.
- The live Render deployment configuration may differ from `render.yaml`; verify the deployed commit, secret settings, health, authenticated chat, public-chat limits, and real-provider failover.
- No full external penetration test has been performed.
- Real Android/Windows device validation and a production end-to-end security review are still required.
- The browser E2E test uses a fake local AI provider; it proves client/gateway wiring, not real-provider availability or model safety.
