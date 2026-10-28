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

## Anti-reverse-engineering: realistic limits and release controls

No client application can be made impossible to reverse engineer. A person who controls a device can inspect downloaded assets, decompile bytecode, instrument runtime behavior, or observe network traffic. Obfuscation is a speed bump, not a security boundary. Never rely on hiding an algorithm, URL, or client-side check to protect secrets or authorize actions.

- **Keep the repository private** and grant access only to trusted collaborators. A private repository protects source access under GitHub permissions; it does not protect code shipped to a user's device.
- **Keep proprietary logic and all credentials server-side.** Do not embed AI/provider keys, API tokens, signing keys, private endpoints, or authorization decisions in the web UI, APK, or Windows executable. Rotate any credential that was ever shipped in a client.
- **Android:** publish only a signed release build for distribution. Enable R8 minification/obfuscation and resource shrinking for release builds; keep debug builds for testing only. Protect the signing key outside GitHub source and use a managed secret/signing process.
- **Windows:** PyInstaller bundles are extractable and Python bytecode may be decompiled. Code signing helps users verify publisher/integrity but does not prevent reverse engineering. Keep sensitive algorithms and authorization server-side.
- **Web:** JavaScript/HTML/CSS delivered to browsers are public to those browsers. Minification may reduce casual readability, but never place secrets or privileged logic there.
- **Integrity and abuse controls:** validate permissions and every sensitive action on the server, use short-lived scoped tokens where appropriate, rate-limit APIs, log security events without secrets, and verify downloaded release hashes/signatures.
- **Release verification:** test the actual release build, confirm debug logging is disabled, inspect the packaged assets for secrets, and document what is still exposed. Do not claim anti-tamper or anti-reversing protection until tested.

### Current evidence / limitations

- The Android workflow currently builds a **debug APK**; it is not a production release. R8 release obfuscation/signing must be added and verified before distributing a release APK.
- The Windows workflow packages a PyInstaller executable; this does not prevent extraction/decompilation and the executable is currently unsigned.
- The web UI is delivered as HTML/CSS/JavaScript and can be inspected by browser users.
- No anti-reverse-engineering measure can guarantee that nobody will analyze or reproduce client-side behavior.

## JARVIS + Eleptical: protect our systems, test others only with authorization

Product objective: make JARVIS and Eleptical difficult to clone or tamper with, while allowing Eleptical to perform **authorized** reverse engineering of third-party software for interoperability, defensive research, malware triage, or security testing. These are separate capabilities and must not share unrestricted privileges.

- **Least privilege:** run analysis in an isolated, disposable environment with no host credentials, no default network access, read-only input samples, CPU/memory/time/output limits, and explicit approval before any external side effect.
- **Scope controls:** require a clear owner/authorization and permitted target scope for dynamic testing. Default to static-only inspection; do not bypass access controls, extract secrets, or test third-party systems without permission.
- **Protect JARVIS/Eleptical internals:** keep credentials, signing keys, proprietary prompts/configuration, model-serving controls, and privileged orchestration on the server or protected infrastructure. Never treat client-side obfuscation as access control.
- **Model and dataset protection:** restrict access to weights, checkpoints, training data, retrieval indexes, evaluation prompts, and deployment configuration; apply least-privilege repository/storage permissions and audit downloads.
- **API hardening:** authenticate privileged endpoints, enforce per-user authorization server-side, apply quotas and request/output limits, and avoid returning internal stack traces, filesystem paths, prompts, or tool secrets.
- **Release integrity:** use signed builds where supported, protect signing keys outside the repository, publish checksums, scan artifacts for secrets, and verify artifacts before installation.
- **Detection and response:** keep security logs free of secrets, alert on unusual export/download volumes and repeated probing, maintain dependency scanning, and have a credential-rotation and release-revocation procedure.
- **Honest limitation:** no software can guarantee that a sufficiently motivated person with device or server access cannot analyze it. Our goal is to minimize exposed information, constrain impact, detect abuse, and make cloning expensive—not promise impossibility.

Eleptical's reverse-engineering capability must be used only on files/systems the operator owns or is explicitly authorized to assess. Its analysis sandbox must not inherit JARVIS production credentials or unrestricted control of the host.
