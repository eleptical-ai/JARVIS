# JARVIS Roadmap

This roadmap tracks the next steps toward a reliable personal JARVIS assistant. Items are planned work, not claims that a feature is already implemented or tested.

## 1. Stabilize the existing project
- [ ] Review the latest GitHub Actions test and client-build results; fix failing checks.
- [ ] Verify cloud health, authentication, CORS, rate limits, and AI-provider configuration.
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

## 4. Planned feature: Reverse Engagement Tool
**Status:** Planned — requirements and supported platforms need to be confirmed.

Goal: help the user discover relevant conversations or communities and manage thoughtful, user-approved engagement, rather than automatically spamming people.

- [ ] Confirm what “reverse engagement” means for this project and which platforms are in scope.
- [ ] Define permitted actions (for example: find relevant public posts/accounts, prepare reply suggestions, or track engagement outcomes).
- [ ] Use official APIs and platform rules; do not scrape private data, bypass access controls, or automate likes/follows/comments/messages in ways that violate platform policies.
- [ ] Require user review and confirmation before any post, comment, follow, or message is sent.
- [ ] Add rate limits, duplicate-action prevention, audit logs, and a clear pause/stop control.
- [ ] Start in read-only / suggestion mode; test with mock data before enabling any approved integrations.
- [ ] Add tests for consent, permissions, rate limits, error handling, and stop behavior.

## 5. Release readiness
- [ ] Run the full Python regression suite and both client build workflows.
- [ ] Verify deployment and end-to-end behavior; a passing build alone is not sufficient.
- [ ] Check secret handling and ensure API keys/tokens are not committed.
- [ ] Publish a release checklist and list any features that remain experimental.

## Definition of “complete”
JARVIS should be called release-ready only after the relevant automated checks pass, the web/cloud deployment is verified, and the supported client workflows are tested on real target devices. Features that depend on external provider keys, platform approvals, or quotas must be clearly documented.
