# JARVIS Final Release Readiness Checklist

This checklist separates automated repository checks from deployment and device checks. A green CI run is not proof that a live deployment or a client device works.

## Verified in GitHub Actions

- [x] Python regression suites and compilation passed on PR #10 (JARVIS tests run #152).
- [x] Python syntax, Excel manifest XML, task-pane JavaScript syntax, and unit checks passed on PR #10 (Python/Excel run #216).
- [x] Reverse Engineering tool is registered as bounded static analysis; uploaded samples are not executed.
- [x] Reverse Engagement tool is suggestion-only and does not publish, like, follow, or message.
- [x] Cloud API regression tests cover missing server-token configuration, malformed JSON, CORS allow-list behavior, reverse-tool routes, and invalid engagement input.
- [x] OpenAI Responses adapter mocked error-path tests cover rate limits, timeouts, malformed/unexpected JSON, and oversized responses.

## Required before release

### Deployment and server configuration
- [ ] Confirm the intended deployment URL and service owner.
- [ ] Confirm `/api/health` is healthy on the deployed service.
- [ ] Verify protected routes reject missing/invalid bearer tokens.
- [ ] Verify CORS permits only the exact trusted HTTPS origins.
- [ ] Verify rate limits, request-size bounds, logs, and safe error responses.
- [ ] Configure provider credentials only in server-side secret settings; never commit keys or package them in clients.
- [ ] Confirm selected provider/model, quota, timeout, and billing expectations before making live AI requests.
- [ ] Test authenticated chat and a live `Research:` / `Deep research:` request; confirm returned citations are useful and point to sources.
- [ ] Test document extraction/analysis with a supported text-based document and document limitations for scanned PDFs/OCR.
- [ ] Invoke `reverse_engineering` through the deployed `/api/tools` and `/api/tools/run` endpoints using a harmless sample; confirm static-only mode.
- [ ] Invoke `reverse_engagement` through the deployed API; confirm draft-only output, human review, and no publishing side effect.

### Client builds and devices
- [ ] Confirm the latest Android debug APK and Windows EXE build workflows completed successfully.
- [ ] Download artifacts from the successful GitHub Actions run and record the run URL/date.
- [ ] Install and smoke-test the APK on a real target Android device.
- [ ] Run the EXE on the target Windows PC; verify cloud connection and local tools.
- [ ] Configure and test the Excel task pane against the correct HTTPS deployment origin.
- [ ] Verify voice capture, speech recognition, spoken responses, and stop/interruption behavior if those are release requirements.
- [ ] Record known limitations, installation steps, and rollback instructions.

### Security and release
- [ ] Confirm no API keys, bearer tokens, or private service credentials are present in commits, artifacts, screenshots, or public logs.
- [ ] Confirm risky actions remain behind approval gates; no arbitrary shell or Python execution is exposed.
- [ ] Review dependency updates and the latest full Python regression suite.
- [ ] Publish a release note that distinguishes tested features from experimental or unavailable integrations.

## Reproducible local checks

Use Python 3.12 or a compatible recent version:

```bash
python -m py_compile jarvis_agent_core_v3.py jarvis_tool_registry.py jarvis_cloud.py jarvis_openai_responses.py test_jarvis_openai_responses.py test_agent_core_v3.py test_cloud_gateway.py test_jarvis_tool_registry.py test_jarvis_cloud_api.py test_jarvis_self_improvement.py
python -m unittest -v test_agent_core_v3 test_cloud_gateway test_jarvis_tool_registry test_jarvis_cloud_api test_jarvis_openai_responses test_jarvis_self_improvement test_windows_tools test_live_cloud_smoke
```

## Release decision

Do not label JARVIS release-ready until all applicable required items above have evidence. Provider API keys, quotas, deployment access, Excel host configuration, and physical Android/Windows devices may require an authorized project operator. Never put secrets in a GitHub issue or pull request.
