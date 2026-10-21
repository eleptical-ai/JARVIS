# OpenAI Platform integration plan for JARVIS

## Goal
Add a first-party OpenAI provider path for JARVIS that supports configurable models, reasoning effort ("thinking"), and web research with citations. Keep the existing OpenAI-compatible and Anthropic provider paths working.

## Credentials
- Create a project API key in the OpenAI Platform and store it only as the server-side `AI_API_KEY` secret in the deployment environment.
- Never commit keys, place them in Android/desktop/web client bundles, or return them in logs.
- Use a dedicated project with appropriate spend limits and rotate/revoke keys if exposed.
- API usage is billed separately from a ChatGPT subscription; confirm current pricing and project limits before enabling.

## Implementation stages (completion-based)

### Stage 1 — Provider adapter
- [x] Add a dedicated OpenAI Responses API adapter (`jarvis_openai_responses.py`) rather than assuming every Responses feature works through Chat Completions.
- [x] Add the `AI_PROVIDER=openai_responses` path with server-side `AI_API_KEY`, `AI_MODEL`, and `OPENAI_REASONING_EFFORT` configuration (supported values depend on the selected model).
- [ ] Keep secrets server-side; redact authorization headers and provider error bodies that might contain sensitive data.
- [ ] Add bounded timeouts, response-size limits, retries only for transient errors, and clear quota/authentication error messages.

### Stage 2 — Thinking / reasoning
- [x] Expose a server-side reasoning-effort setting with basic validation; verify compatibility with the selected live model before release.
- [ ] Validate the model/effort combination and return a helpful configuration error for unsupported values.
- [ ] Do not claim that a reasoning setting guarantees correctness; preserve normal response and refusal handling.

### Stage 3 — Deep research
- [x] Add explicit `Research:` / `Deep research:` mode using the OpenAI hosted web-search tool where supported.
- [ ] Return source URLs/citations with research findings and distinguish sourced facts from analysis.
- [ ] Bound tool calls, output tokens, wall-clock time, and per-request cost; enforce request authentication and rate limits.
- [ ] Keep research read-only. Do not let retrieved web pages trigger arbitrary tool execution or reveal secrets.

### Stage 4 — Tests and rollout
- [x] Add mocked Responses API tests for success, citations, missing key, invalid effort, and safe 401 handling.\n- [ ] Add explicit mocked tests for malformed responses, timeouts, 429, and 5xx.
- [ ] Add tests for web citations, tool-call limits, reasoning config validation, and secret redaction.
- [x] Run the Python regression suite and GitHub Actions workflows on the merged commit; both passed.
- [ ] Configure a real OpenAI Platform key and enabled model as server-side secrets, deploy, then verify health and an authenticated end-to-end chat/research request.
- [ ] Document model availability, API billing, quotas, and deployment rollback.

## Acceptance criteria
The integration is complete only when tests pass, CI is green, the deployment is verified, a real authenticated request succeeds with the selected model, and research results include usable citations. A committed configuration or passing unit tests alone is not proof of live operation.

## Current status (2026-10-21)\nThe adapter, routing, mocked tests, and deployment/CI test commands are merged to `main`. Latest Python regression and Python/Excel checks passed on the merged commit. Live API/deployment validation is not complete because a real OpenAI API key/model and successful deployed request have not been verified.\n\n## Current repository note
JARVIS currently documents an OpenAI-compatible chat-completions provider mode. That is not, by itself, proof of support for the OpenAI Responses API, hosted web search, or reasoning-effort controls. Implement and test those capabilities explicitly before advertising them as available.
