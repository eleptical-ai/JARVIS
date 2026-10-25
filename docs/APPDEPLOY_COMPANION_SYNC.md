# JARVIS AppDeploy Companion — Feature Sync

This document tracks the companion interface currently deployed at https://jarvis-zv7efv.v2.appdeploy.ai/ and the work required to converge it with this repository. It is a feature/status record, not a claim that every listed service is implemented in this Python repository.

## Feature inventory

| Area | Current companion capability | Repository integration status |
|---|---|---|
| Overview | Workspace overview and navigation | Needs explicit UI/API parity work |
| AI Assistant | Chat through the companion backend's platform AI | This repository already has a chat gateway and provider adapters; interfaces are not yet unified |
| AI model routing | OpenRouter `openrouter/free` first, platform AI fallback in the companion backend | Companion change deployed; OpenRouter secret is still pending configuration and live provider verification |
| AI Tools Hub | Catalogue of available tools and workflows | Map each entry to a real allow-listed tool; catalogue presence alone is not integration |
| AI Ecosystem | Directory of cloud/local models, frameworks, creative tools, data and developer tooling | Existing provider catalogue and hybrid free-first router in this repository; verify parity item by item |
| Mission Control | Mission brief, bounded planning loop, persisted task plan, risk/verification gates | Companion planner persists queued tasks; tasks are NOT automatically executed |
| Agent Control | Goal-to-plan workflow with local review/approve/reject | Approval records review only; does not grant shell, browser, repository or device access |
| Education | Exam practice, tutoring, language learning and study plans | Needs end-to-end parity tests against repository web/client APIs |
| App Builder | App-building workflow UI | Needs scoped implementation and sandbox tests; do not claim arbitrary app deployment |
| Media Center | Local media selection/playback interface | Needs browser/device compatibility tests and explicit supported-format list |
| News & Research | Research and news workflow UI | Repository research adapters need live provider and citation verification |
| Tasks | Task list with cloud workspace sync and browser-local fallback | Repository needs compatible persistence/API contract and tenant isolation before multi-user use |
| Roadmap | Completion-based project roadmap | Keep feature statuses evidence-based and update only after tests |
| GitHub | Repository overview/integration surface | Repository connector must use least-privilege credentials and report actual actions |
| Integrations | Integration directory and configuration entry points | Each connector needs server-side secrets, permission scopes, tests and a verified status |
| Security | Security guidance/status surface | Keep auth, rate limiting, CORS allow-list, secret redaction, input bounds and regression tests |
| Reverse Engineering Lab | Static file triage, hashes/signatures/strings/archive metadata | Repository already documents bounded static analysis; uploaded samples must never be executed |
| Reverse Engagement | Suggestion-only engagement/reply drafting | Draft-only; no unapproved posting, likes, follows, scraping private data or account automation |
| Persistent mission history | Unique mission IDs and server-side mission records | Companion stores mission plans; long-term user memory and tenant isolation are separate work |
| Free-first/local AI | Ollama and optional hosted free-tier providers | Repository hybrid provider routing supports configured providers; local Ollama must run on the gateway host when used by that gateway |
| Windows desktop | Chat client and local self-improvement review journal | Existing desktop implementation; real-device install and security checks remain required |
| Android | WebView client and debug APK workflow | Build artifacts are not proof of real-device validation |
| Excel add-in | Task-pane starter and manifest template | Manifest must be configured for the target HTTPS origin and tested in Excel |
| Cross-platform goal | Future consistent web/Windows/Android/iOS/macOS experience | Goal, not a completed feature; each client needs parity and release tests |

## Current safety and completion rules

- Do not commit API keys, bearer tokens, private URLs containing credentials, or user data.
- Keep provider secrets server-side and expose only non-sensitive connection status.
- A plan being approved or saved is not the same as executing it.
- Use allow-listed tools, bounded inputs, explicit approval gates and sandboxing for any future execution capability.
- Do not test third-party websites, accounts, devices or repositories without authorization.
- Label every integration as **connected** only after configuration, automated tests and a live smoke test pass.
- Free-tier quotas, model availability, billing rules and provider terms may change. Do not promise unlimited free inference.
- Treat AppDeploy companion and this repository as separate deployments until a tested API contract and release workflow explicitly connect them.

## Completion gates

1. **Inventory:** map every visible companion section to an API, module, test and owner.
2. **API parity:** document request/response schemas; reject invalid input; test failure and timeout paths.
3. **Provider routing:** test free-first selection, unavailable provider fallback, empty responses, rate limits and missing secrets with mocked tests; perform a live smoke test only when credentials are configured.
4. **Persistence:** verify create/read/update behavior across refresh, with per-user isolation before multi-user release.
5. **Security:** test authentication, authorization, CORS, rate limits, secret redaction, request-size bounds and approval gates.
6. **Clients:** run browser E2E plus Windows and Android builds; separately record real-device installation results.
7. **Release:** check GitHub Actions, deployed health, provider smoke test and rollback path. A green build alone is not a release sign-off.

## Latest companion change

The companion backend was updated to try the OpenRouter free-model router first and fall back to the platform AI when the key is absent or the request fails. Deployment was reported ready with no frontend/backend errors. The secure `OPENROUTER_API_KEY` entry remains unsubmitted, so external model routing is **not yet live-verified**. This code is not automatically present in the Python repository; porting it requires matching the repository's provider-adapter and secret-management conventions.
