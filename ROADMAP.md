# JARVIS Roadmap

This roadmap tracks the next steps toward a reliable personal JARVIS assistant. Items are planned work, not claims that a feature is already implemented or tested.

## 1. Stabilize the existing project
- [x] Review the latest GitHub Actions Python test and build checks for the OpenAI integration; latest checks passed on the merged commit.
- [ ] Verify client-build workflows and install APK/EXE on target devices.
- [ ] Verify deployed cloud health, authentication, CORS, rate limits, and AI-provider configuration.
- [x] Add and pass local HTTP regression tests for missing API-token configuration, malformed JSON, and CORS allow-list behavior (PR #10; JARVIS tests run #152 and Python/Excel checks run #216 passed before merge).
- [x] Fix DuckDuckGo web-search result whitespace normalization and verify the regression test in GitHub Actions (run 140 and Python/Excel checks run 204 passed).
- [ ] Test web chat, memory behavior, allow-listed tools, and document analysis.
- [ ] Keep risky actions behind explicit approval; do not expose arbitrary shell or code execution.

## 2. Validate client builds
- [ ] Build and smoke-test the Android debug APK on a real device.
- [ ] Build and smoke-test the Windows desktop EXE on a target PC.
- [ ] Document installation, configuration, troubleshooting, and known limitations.
- [ ] Verify voice capture, speech recognition, spoken responses, and immediate stop commands (including Hindi/Hinglish variants).

## 3. Improve the assistant experience
- [ ] Improve conversational memory with clear user control over what is stored.
- [ ] Improve voice reliability and interruption/stop-command priority.
- [ ] Add clearer connection, provider-quota, and error-status messages.
- [ ] Add regression tests for core workflows and supported languages.

## 4. Reverse Engineering Tool
**Status:** Initial static-analysis tool added to the registry; tests and end-to-end UI verification still need to pass.

- [x] Add bounded static file triage for caller-supplied files up to 5 MiB.
- [x] Detect common file signatures, calculate SHA-256/MD5 hashes, list bounded printable strings, and preview ZIP/APK metadata without running the file.
- [x] Register the tool in JARVIS's allow-listed tool registry so the existing `/api/tools` and `/api/tools/run` routes can discover it.
- [x] Add regression tests for basic analysis and invalid base64 input.
- [x] Verify GitHub Actions Python regression suite for the merged integration; checks passed.
- [ ] Verify the deployed API and web UI expose and can invoke the tool end-to-end.
- [ ] Consider deeper formats (PE sections/imports, DEX/ELF metadata) only with bounded parsers and tests.

## 5. Reverse Engagement Tool
**Status:** A safe suggestion-only prototype is registered and covered by unit tests. Platform integrations, live discovery, and publishing are not implemented.

Goal: help the user discover relevant conversations or communities and manage thoughtful, user-approved engagement, rather than automatically spamming people.

- [x] Define an initial safe scope: user-supplied public-post text to reply suggestions and an engagement plan, with no automated posting.
- [ ] Confirm target platforms and what platform-specific discovery means for this project.
- [ ] Define permitted actions (for example: find relevant public posts/accounts, prepare reply suggestions, or track engagement outcomes).
- [ ] Use official APIs and platform rules; do not scrape private data, bypass access controls, or automate likes/follows/comments/messages in ways that violate platform policies.
- [ ] Require user review and confirmation before any post, comment, follow, or message is sent.
- [ ] Add rate limits, duplicate-action prevention, audit logs, and a clear pause/stop control.
- [x] Start in suggestion-only mode; add unit tests for the draft output and invalid inputs.
- [x] Add local HTTP API regression tests for `/api/tools/run` covering static-only reverse-engineering output, suggestion-only reverse engagement, and invalid engagement input; GitHub Actions run #148 and Python/Excel run #212 passed on PR #8 before merge.
- [ ] Verify the deployed `/api/tools` and `/api/tools/run` path end-to-end.
- [ ] Add tests for consent, permissions, rate limits, error handling, and stop behavior.

## 6. OpenAI Platform: Deep Research + Thinking
**Status:** Responses adapter, explicit research routing, mocked tests, and CI/deployment build checks are merged to `main`; live API/deployment verification remains incomplete. See [OPENAI_PLATFORM_INTEGRATION.md](OPENAI_PLATFORM_INTEGRATION.md).

- [x] Add a dedicated OpenAI Responses API provider adapter while preserving existing provider modes.
- [ ] Configure server-side API credentials safely; never commit keys or bundle them into clients.
- [x] Add configurable reasoning-effort (“thinking”) with basic value validation; model-specific compatibility still needs live verification.
- [x] Add explicit research mode with hosted web search and source citation extraction.
- [ ] Bound tool calls, timeouts, response sizes, rate limits, and per-request cost.
- [x] Test mocked success, missing keys, invalid reasoning effort, HTTP authentication failure handling, and citation parsing.
- [x] Add explicit mocked tests for quota/rate-limit responses, timeouts, malformed/non-object payloads, and oversized responses; GitHub Actions run #143 and Python/Excel run #207 passed on PR #6 before merge.
- [x] Run the full Python regression suite and CI workflows on the merged commit.
- [ ] Configure the server-side OpenAI key/model, deploy, and verify an authenticated live chat and research request.
- [ ] Document API billing/quotas and rollback steps.

## 7. Release readiness
- [ ] Run the full Python regression suite and both client build workflows.
- [ ] Verify deployment and end-to-end behavior; a passing build alone is not sufficient.
- [ ] Check secret handling and ensure API keys/tokens are not committed.
- [ ] Publish a release checklist and list any features that remain experimental.

## Definition of “complete”
JARVIS should be called release-ready only after the relevant automated checks pass, the web/cloud deployment is verified, and the supported client workflows are tested on real target devices. Features that depend on external provider keys, platform approvals, or quotas must be clearly documented.
