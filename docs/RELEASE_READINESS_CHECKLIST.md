# JARVIS Release Readiness Checklist

This checklist is the release gate for JARVIS. A feature is not considered complete merely because code or a workflow exists. Record evidence from the actual run/deployment/device test before marking an item complete.

## 1. Repository and CI
- [ ] Inspect the latest run for `.github/workflows/jarvis-tests.yml`.
- [ ] Inspect the latest run for `.github/workflows/build-clients.yml`.
- [ ] Run the documented Python compile and unittest commands.
- [ ] Record commit SHA, run URLs, job conclusions, and any failures.
- [ ] Confirm secrets and API keys are not committed.

## 2. AI provider and Deep Research
- [ ] Configure provider credentials only in server-side secret/environment settings.
- [ ] Confirm the selected model is enabled for the configured API project.
- [ ] Test normal chat using a live request.
- [ ] Test a `Deep research:` request and confirm citations are returned and valid.
- [ ] Test missing key, invalid model/configuration, timeout, rate limit/quota, and malformed provider response.
- [ ] Confirm request limits and cost/quota messaging are documented.

## 3. Cloud service
- [ ] Deploy to the intended host and record the deployment URL privately.
- [ ] Check `/api/health` and verify authenticated routes.
- [ ] Verify CORS allow-list, authentication, rate limiting, and error responses.
- [ ] Test chat, tool listing, tool execution, and document extraction end-to-end.
- [ ] Confirm public endpoints do not expose secrets or unsafe arbitrary command execution.
- [ ] Verify memory and uploaded content handling is appropriate for a single-user test deployment.

## 4. Reverse Engineering Tool
- [ ] Confirm `reverse_engineering` appears in `/api/tools`.
- [ ] Test valid small text, ZIP/APK sample, invalid base64, empty file, and over-limit input.
- [ ] Confirm files are never executed and archive contents are not extracted.
- [ ] Confirm output labels indicators as heuristics, not a malware verdict.
- [ ] Verify the deployed `/api/tools/run` route.

## 5. Reverse Engagement Tool
- [ ] Confirm `reverse_engagement` appears in `/api/tools`.
- [ ] Test each supported goal/tone and invalid or over-limit input.
- [ ] Confirm output is suggestion-only and `sent` remains false.
- [ ] Keep platform integrations disabled until official API access, platform rules, user consent, rate limits, duplicate prevention, audit logging, and pause/stop behavior are tested.
- [ ] Require user review and confirmation before any future external publish/action.

## 6. Android and Windows clients
- [ ] Verify the latest Android debug APK artifact is present and downloads successfully.
- [ ] Install and smoke-test APK on a real target Android device.
- [ ] Verify microphone permission, voice input, spoken output, connectivity, and stop/interruption behavior.
- [ ] Verify the Windows EXE artifact is present and downloads successfully.
- [ ] Run the EXE on the target PC and test cloud connection and local allow-listed tools.
- [ ] Test OCR only where Tesseract and required language data are installed.
- [ ] Document unsigned-build warnings and known limitations.

## 7. Excel add-in
- [ ] Replace manifest placeholder URLs with the actual HTTPS origin.
- [ ] Validate CORS and authentication configuration.
- [ ] Sideload into a supported Excel environment and test task-pane workflows.
- [ ] Do not ship a shared bearer token in a public or multi-user client.

## 8. Final release gate
- [ ] All relevant CI checks pass on the release candidate commit.
- [ ] Cloud and client end-to-end tests have recorded evidence.
- [ ] Security and secret-handling review is complete.
- [ ] Known limitations and provider costs/quotas are documented.
- [ ] Release notes and rollback instructions are ready.
- [ ] Only then mark the release as ready.

## Evidence log
For every checked item, record the date, commit SHA, workflow/deployment/device version, result, and relevant link. Never paste API keys, bearer tokens, or private credentials into this file or issues.
