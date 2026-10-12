# JARVIS

Personal AI assistant project with a free-first cloud gateway and cross-platform client work in progress.

## What is in this repository

- `jarvis_agent_core_v3.py` — standard-library agent core, chat routing, memory, calculator/time helpers, and approval-gate behavior.
- `jarvis_cloud.py` — HTTP gateway, bearer-token authentication for protected endpoints, optional AI-provider adapter, public-chat rate limiting, health endpoint, and document/tool routes.
- `jarvis_tool_registry.py` — allow-listed tools. It does not expose arbitrary shell commands, arbitrary Python, filesystem mutation, or OS control.
- `web/` — browser-facing JARVIS interface, tool panel, and document upload/extract/analyze UI.
- `excel-addin/` — Excel task-pane starter and manifest template.
- `android/` — Android WebView client project; the client build workflow produces a debug APK artifact.
- `desktop/` — Windows desktop chat client; the client build workflow packages an EXE artifact.
- `test_agent_core_v3.py`, `test_cloud_gateway.py`, `test_jarvis_tool_registry.py`, `test_jarvis_cloud_api.py` — core, gateway, registry, and HTTP API regression tests.
- `render.yaml` — free-tier Render blueprint template.
- `.github/workflows/jarvis-tests.yml` — CI workflow for all four Python test suites.

## Current verified scope

The repository contains the cloud gateway, web UI, allow-listed tools, document extraction/analysis routes, and automated Python test suites. The CI workflow and Render build command are configured to compile the Python files and run all four suites.

**A configured workflow is not the same as a passing workflow.** Check the GitHub Actions page for the latest run result. The live Render endpoint could not be independently verified from this environment, and no claim is made here that deployment, Excel sideloading, Android APK installation, or Windows EXE installation has passed end-to-end testing.


## Build client artifacts

Every push that changes `android/`, `desktop/`, or `.github/workflows/build-clients.yml` triggers the **Build JARVIS clients** workflow. It attempts to build:
- `jarvis-android-debug-apk` — Android debug APK, intended for personal testing and not Play Store release.
- `jarvis-windows-exe` — Windows desktop EXE, unsigned and not a production installer.

Open the repository's GitHub Actions page and download the artifacts from a successful run. A workflow file being present does not prove a build succeeded; both artifacts must be present in a completed successful run. The Android app wraps the configured cloud web interface and requires the service to be reachable. The Windows client uses the public-chat API and also requires working server-side AI configuration.

## Run tests locally

Use Python 3.12 or a compatible recent Python version:

```bash
python -m py_compile jarvis_agent_core_v3.py jarvis_tool_registry.py jarvis_cloud.py test_agent_core_v3.py test_cloud_gateway.py test_jarvis_tool_registry.py test_jarvis_cloud_api.py
python -m unittest -v test_agent_core_v3 test_cloud_gateway test_jarvis_tool_registry test_jarvis_cloud_api
```

## AI provider configuration

The cloud gateway supports two provider modes:
- `AI_PROVIDER=openai_compatible` (default): use `AI_BASE_URL`, `AI_MODEL`, and `AI_API_KEY` with an OpenAI-compatible `/chat/completions` endpoint. The Render blueprint defaults to Google Gemini OpenAI compatibility (`https://generativelanguage.googleapis.com/v1beta/openai`) and `gemini-3.8-flash` as a free-first starting point; check your AI Studio quota and ensure the project/key is on the free tier. This is quota-limited, not unlimited.
- `AI_PROVIDER=anthropic`: use `ANTHROPIC_BASE_URL=https://api.anthropic.com`, `AI_MODEL` set to an available Claude model, and `AI_API_KEY` containing an Anthropic Console API key. This mode calls Anthropic's native `/v1/messages` API.

GitHub Copilot's included model usage is not itself an Anthropic API key or a general-purpose token that a Render service can reuse. Use credentials only through their documented provider interface; do not scrape, copy, or repurpose private session tokens. Claude Console API access and billing/credits depend on the account and plan. Never commit a real key to this repository.

## Render deployment notes

- Keep the service on the free plan unless you explicitly choose otherwise.
- Set `AI_API_KEY` only if you have a valid provider key and remaining quota. A provider key is not guaranteed to be free.
- Render generates `JARVIS_API_TOKEN` from the blueprint setting; keep it secret and do not paste it into public issues or screenshots.
- The blueprint's default AI endpoint/model are examples. Update them to match the provider configured in the Render dashboard.
- Use `/api/health` to inspect service status after deployment. A healthy HTTP endpoint alone does not prove AI chat works; test authenticated chat separately.
- The public-chat route, if enabled, is rate-limited by client IP. Public deployments should add stronger abuse controls and per-user authentication before broad release.

## Security and product limitations

- The approval endpoint records approval state but does not execute operating-system actions.
- Document analysis requires a configured AI provider. Text extraction is not OCR; scanned PDFs without an embedded text layer are not supported.
- The Excel manifest contains deployment-specific URLs and must be configured for the actual HTTPS origin before sideloading.
- The task-pane token field is suitable only for a trusted personal test setup. Do not ship a shared bearer token to a public multi-user client.
- File-based memory is not tenant-isolated and is not production-ready for multiple users.
- An installable Android APK and signed Windows EXE are separate build deliverables; they are not considered complete until built and installed/tested on target devices.

## Free-first next steps

1. Review the latest GitHub Actions result.
2. Confirm Render build and live health status.
3. Test authenticated AI chat, tools, and document extraction against the deployed service.
4. Replace Excel manifest placeholders and test the add-in in Excel 2021.
5. Build and install the Android APK and Windows EXE using their platform toolchains.
