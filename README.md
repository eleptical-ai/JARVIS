# JARVIS

Personal AI assistant project with a free-first cloud gateway and cross-platform client work in progress.

## What is in this repository

- `jarvis_agent_core_v3.py` — standard-library agent core, chat routing, memory, calculator/time helpers, and approval-gate behavior.
- `jarvis_cloud.py` — HTTP gateway, bearer-token authentication for protected endpoints, optional AI-provider adapter, public-chat rate limiting, health endpoint, and document/tool routes.
- `jarvis_tool_registry.py` — allow-listed tools. It does not expose arbitrary shell commands, arbitrary Python, filesystem mutation, or OS control.

- `jarvis_reverse_engineering.py` — bounded static-only file triage (file signatures, hashes, printable strings, ZIP/APK metadata); uploaded samples are not executed.
- `web/` — browser-facing JARVIS interface, tool panel, and document upload/extract/analyze UI.
- `excel-addin/` — Excel task-pane starter and manifest template.
- `android/` — Android WebView client project; the client build workflow produces a debug APK artifact.
- `desktop/` — Windows desktop chat client and [Windows installation/troubleshooting guide](desktop/INSTALL_WINDOWS.md).
- `jarvis_self_improvement.py` — bounded local feedback journal and deterministic improvement-review suggestions; it never edits code or uploads feedback.
- `test_agent_core_v3.py`, `test_cloud_gateway.py`, `test_jarvis_tool_registry.py`, `test_jarvis_cloud_api.py` — core, gateway, registry, and HTTP API regression tests.
- `render.yaml` — free-tier Render blueprint template.
- `.github/workflows/jarvis-tests.yml` — CI workflow for Python test suites.
- `.github/workflows/build-clients.yml` — Windows EXE and Android debug APK build workflow.

## Current verified scope

The repository contains the cloud gateway, web UI, allow-listed tools, document extraction/analysis routes, and automated Python test suites. CI is configured to compile the Python files and run the regression suites.

A configured workflow is not the same as a passing workflow. Check the [GitHub Actions page](https://github.com/vivekshende812/JARVIS/actions) for the latest run result. A successful build does not prove that deployment, Excel sideloading, Android APK installation, or Windows EXE installation has passed end-to-end testing on your device.

## Download and run JARVIS on Windows

1. Open [Build JARVIS clients](https://github.com/vivekshende812/JARVIS/actions/workflows/build-clients.yml).
2. Open the newest successful run (green check mark).
3. Download the `jarvis-windows-exe` artifact and extract its ZIP.
4. Run `JARVIS.exe` from the extracted folder.

The EXE is a portable, unsigned desktop client, not a signed installer. Windows SmartScreen may warn. Read [desktop/INSTALL_WINDOWS.md](desktop/INSTALL_WINDOWS.md) for first launch, connection checks, local tools, OCR setup, troubleshooting, and security notes.

Every push that changes `android/`, `desktop/`, `web/`, `jarvis_cloud.py`, `jarvis_tool_registry.py`, or the build workflow triggers the client build workflow. It produces:
- `jarvis-android-debug-apk` — Android debug APK, intended for personal testing and not Play Store release.
- `jarvis-windows-exe` — Windows desktop EXE, unsigned and not a production installer.

The Windows app uses the configured cloud service for general chat and requires server-side AI provider configuration. The local allow-listed tools are separate from the cloud chat service.

## Run tests locally

Use Python 3.12 or a compatible recent Python version:

```bash
python -m py_compile jarvis_agent_core_v3.py jarvis_tool_registry.py jarvis_cloud.py jarvis_openai_responses.py test_jarvis_openai_responses.py test_agent_core_v3.py test_cloud_gateway.py test_jarvis_tool_registry.py test_jarvis_cloud_api.py test_jarvis_self_improvement.py
python -m unittest -v test_agent_core_v3 test_cloud_gateway test_jarvis_tool_registry test_jarvis_cloud_api test_jarvis_openai_responses test_jarvis_self_improvement test_security_hardening test_windows_tools test_live_cloud_smoke
```

## Optional Claude code review (manual, read-only)

JARVIS includes an opt-in GitHub Actions workflow at `.github/workflows/claude-review.yml`. It uses Claude as an independent code reviewer, not as a place to host the JARVIS server.

1. An authorized repository maintainer adds an Anthropic API key as the GitHub Actions secret `ANTHROPIC_API_KEY` (never commit the key or paste it into chat).
2. Open **Actions → Manual Claude code review → Run workflow**.
3. Select the base branch (normally `main`) and the feature branch to review.
4. Read the review in the workflow run's summary and verify all findings yourself.

The workflow runs only when manually dispatched, has read-only repository permissions, sends a bounded sanitized text diff, and does not edit files, create/merge PRs, run project code, or deploy. Secret redaction is best-effort, not a guarantee. Review requests may incur Anthropic API charges; a Claude account or website subscription does not necessarily include API credits. The workflow has not been live-tested until a repository maintainer configures the secret and runs it.

## Recursive self-improvement (safe mode)

The Windows desktop client includes a **Self-improvement** panel. It records feedback you explicitly enter in `~/.jarvis/self_improvement.json` (or the path set by `JARVIS_IMPROVEMENT_FILE`) and groups recurring themes into suggestions for regression tests and workflow improvements. The journal is bounded to 200 entries and 2,000 characters per entry. It is local-only and does not store chat transcripts, call an AI provider, edit source code, execute commands, or upload feedback. Review suggestions, then make code changes separately with a backup and tests; keep security and approval gates enabled.

## AI provider configuration

The cloud gateway supports `openai_compatible`, `anthropic`, `openai_responses`, and `hybrid` provider modes. The hybrid router can try configured providers in sequence and automatically fail over when a provider errors or returns an empty answer.

- **Free-first automatic failover:** set `AI_PROVIDER=hybrid` and optionally `JARVIS_AI_FREE_ONLY=true`. The router supports local Ollama plus hosted Gemini, Groq, OpenRouter's free-model route, and Mistral, followed by optional OpenAI, Claude, and DeepSeek providers in normal hybrid mode. Configure only the server-side keys you want to use: `GEMINI_API_KEY` (or `GOOGLE_API_KEY`), `GROQ_API_KEY`, `OPENROUTER_API_KEY`, and `MISTRAL_API_KEY`; paid-capable providers use `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, and `DEEPSEEK_API_KEY`. In free-only mode, only Ollama and the configured free-tier hosted providers are attempted; paid-capable providers are excluded. If no hosted free-provider keys are configured, it falls back only to local Ollama. Free-tier eligibility, model IDs, quotas, and rate limits can change; a provider key does not guarantee unlimited free use. **Do not enable local Ollama on Render unless Ollama runs inside that same service**; `127.0.0.1` is the gateway host, not your PC. Ollama local inference has no provider API charge but uses your hardware, power, disk, and download bandwidth.
- `AI_PROVIDER=hybrid`: enable task-based routing across OpenAI, Anthropic Claude, and DeepSeek. Configure one or more server-side keys: `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, and `DEEPSEEK_API_KEY`. Optional model settings are `OPENAI_MODEL` (default `gpt-4.1`), `CLAUDE_MODEL` (default `claude-sonnet-4-5`), and `DEEPSEEK_MODEL` (default `deepseek-chat`). Optional endpoint settings: `OPENAI_BASE_URL`, `ANTHROPIC_BASE_URL`, and `DEEPSEEK_BASE_URL`. The router prefers Claude for code/repository tasks, DeepSeek for explicitly low-cost/routine tasks, and OpenAI for general requests; it falls back to other configured providers after a request error. Set `JARVIS_AI_PREFERRED_PROVIDER=openai|claude|deepseek` to override the preference order. Provider keys stay on the server and must never be committed. Routing is heuristic; provider availability, model names, API billing and quotas depend on your provider accounts. Hybrid routing is not automatically active until `AI_PROVIDER=hybrid` and at least one supported API key are configured in the hosting environment.
- `AI_PROVIDER=openai_responses`: use the first-party OpenAI Responses API adapter in `jarvis_openai_responses.py`. Set `AI_API_KEY` to an OpenAI Platform API key and `AI_MODEL` to a model enabled for that API project. Optional server-side settings: `OPENAI_REASONING_EFFORT=medium`, `OPENAI_BASE_URL=https://api.openai.com/v1`, and `OPENAI_TIMEOUT_SECONDS=45`. To request web research, prefix the chat message with `Research:` or `Deep research:`. Reasoning settings and hosted web search depend on model/API support and project quota. Do not switch a live deployment to this provider until its OpenAI key and model have been configured.

GitHub Copilot's included model usage is not itself an Anthropic API key or a general-purpose token that a Render service can reuse. Use credentials only through their documented provider interface; do not scrape, copy, or repurpose private session tokens. Provider API access and billing/credits depend on the account and plan. Never commit a real key to this repository.

## AI Council (independent model review)

The feature branch adds `jarvis_ai_council.py` and an authenticated `POST /api/council` endpoint. This endpoint asks up to three configured providers for independent opinions; it does not execute tools or guarantee that a majority is correct.

Example request (use your own private gateway URL and keep the bearer token secret):

```bash
curl -X POST "$JARVIS_BASE_URL/api/council" \
  -H "Authorization: Bearer $JARVIS_API_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message":"Review this proposed architecture and list risks","max_models":3}'
```

- The gateway's normal bearer-token authentication applies.
- Default policy excludes paid-capable providers from Council responses. The server operator can explicitly set `JARVIS_AI_COUNCIL_ALLOW_PAID=true` to permit them.
- Only providers already configured in the gateway can respond. Missing credentials, rate limits and provider outages may reduce the number of opinions or make the request unavailable.
- Model opinions are untrusted suggestions. Verify critical facts and review proposed changes before acting.
- Run the Council unit tests with `python -m unittest -v tests.test_ai_council` if the repository's `tests` directory is importable as a package, or `python -m unittest discover -s tests -p 'test_ai_council.py' -v`.

## Render deployment notes

- Keep the service on the free plan unless you explicitly choose otherwise.
- Render free-service availability, sleep behavior, quotas, and terms can change.
- Set `AI_API_KEY` only if you have a valid provider key and have confirmed the quota/price for your account. A provider key is not guaranteed to be free.
- Keep `JARVIS_API_TOKEN` secret; the blueprint can generate it automatically.
- Set `CORS_ALLOWED_ORIGINS` to the exact HTTPS origin hosting the Excel task pane, not a wildcard.
- Use `/api/health` to inspect service status after deployment. A healthy HTTP endpoint does not prove AI chat works or that quota remains.
- Public chat is rate-limited by client IP. Public deployments should add stronger abuse controls and per-user authentication before broad release.

## Deep-web and Tor onion research

JARVIS already has public-web search and a hosted web-research mode. The optional `onion_fetch` tool adds **read-only retrieval of public Tor .onion pages**; it does not provide anonymity for the user, crawl the dark web, or bypass access controls.

To enable it, operate a Tor service and an HTTP proxy (for example, Privoxy configured to route through Tor) in an isolated, controlled environment. Set the server-side environment variable `JARVIS_TOR_HTTP_PROXY` to that proxy's internal URL. Keep the proxy bound to a private interface and do not expose it publicly. Without this variable, onion fetching fails closed. The hosted Render service does not get a Tor connection automatically merely by setting the variable; the proxy must be reachable from that service.

Guardrails: only HTTP(S) URLs ending in `.onion`, GET requests, HTML/plain text, 15-second timeout, 1 MB response cap, 12,000-character extracted text cap, redirects blocked, no downloads or scripts, and no direct-connection fallback. Treat retrieved content as untrusted. Do not use this tool to access private accounts, stolen data, illegal marketplaces, or evade authorization. The service is not a complete Tor Browser and does not provide browser fingerprint protection.

## Security and product limitations

- The approval endpoint records approval state but does not execute operating-system actions.
- Document analysis requires a configured AI provider. Text extraction is not OCR; scanned PDFs without an embedded text layer are not supported.
- The Excel manifest contains deployment-specific URLs and must be configured for the actual HTTPS origin before sideloading.
- The task-pane token field is suitable only for a trusted personal test setup. Do not ship a shared bearer token to a public multi-user client.
- File-based memory is not tenant-isolated and is not production-ready for multiple users.
- OCR in the Windows client additionally requires the external Tesseract engine and suitable language data.
- The Windows EXE is unsigned and is not considered fully installed/tested until run on the target PC.
- Do not put API keys, bearer tokens, or private service credentials in commits, screenshots, public issues, or chat messages.

## Free-first next steps

1. Review the latest [GitHub Actions result](https://github.com/vivekshende812/JARVIS/actions).
2. Confirm Render build and live health status.
3. Test authenticated API routes, public AI chat, tools, and document extraction against the deployed service.
4. Replace Excel manifest placeholders and test the add-in in Excel.
5. Download the latest Windows EXE and test it on the target PC.
6. Verify provider quota and billing settings before making AI requests you expect to be free.

## REA advanced reverse-engineering integration

JARVIS has an optional local integration guide for **[REA (Reverse Engineer Anything)](https://github.com/morluto/rea)**. REA exposes specialist MCP workflows for Android APKs/signatures/devices, native binaries, JavaScript/Electron, .NET, websites, firmware, and other artifacts. It returns evidence and limitations; available analysis depends on the host and optional tools such as JADX/JDK or Ghidra.

- [JARVIS REA integration and setup guide](docs/REA_INTEGRATION.md)
- REA runs locally on the user's workstation. Do not upload private APKs, binaries, decompiled source, or device data to the JARVIS cloud gateway just to use REA.
- Install/register REA with the official `npx rea-agents setup` flow and review the generated MCP configuration before approving it.
- JARVIS's existing `reverse_engineering` tool remains a separate bounded static-triage fallback (5 MiB input cap); it is not the full REA engine.

**Status:** the repository now documents the integration contract and local setup. A live REA MCP session, workstation installation, hosted bridge, and end-to-end APK analysis are not yet verified. The hosted Render service cannot directly access files or Android devices on the user's PC. Runtime interactions with a target require separate explicit approval.

## REA advanced reverse-engineering tools

JARVIS now registers optional `rea_status` and `rea_analyze` tools that call
the official REA CLI on the same machine as the Python backend. Supported
workflows include Android APK package inspection, .NET/managed assemblies,
generic artifacts, JavaScript/Electron applications, ELF notes, and SQLite
databases. Configure `JARVIS_REA_CLI` when `rea` is not on PATH.

The adapter uses fixed command names, no shell, absolute local paths, a 1 GiB
input-file ceiling, a 180-second timeout, and a 2 MiB JSON response ceiling.
Install REA and its optional providers separately. On Render, it can only see
files on the Render instance; for private phone/PC APK analysis, run the JARVIS
backend and REA locally on that same device.

See [REA integration and setup](docs/REA_INTEGRATION.md). This optional feature
does not remove JARVIS's existing bounded static file triage.

## Reverse engineering tool

JARVIS now registers `reverse_engineering` through the existing tool API. It accepts a caller-supplied file encoded as base64 (`filename`, `content_base64`, maximum 5 MiB), returns a SHA-256/MD5 digest, best-effort file-type identification, bounded printable strings, heuristic indicators, and a ZIP/APK entry preview. It is static triage only: it does not execute samples, unpack archive contents, or declare a file safe/malicious. Results are heuristic and must be reviewed by a person. Use the existing `/api/tools` endpoint to discover the tool and `/api/tools/run` to invoke it with `{"tool":"reverse_engineering","arguments":{"filename":"sample.apk","content_base64":"<base64-data>"}}`; follow the gateway's normal authentication/configuration requirements.

## Reverse engagement tool

JARVIS includes a suggestion-only `reverse_engagement` tool for user-supplied public-post text. It can draft a reply and a small engagement plan with a chosen goal/tone. It never logs into social accounts, scrapes private data, or publishes/likes/follows/messages. Find it through `/api/tools` and call `/api/tools/run` with a payload such as:

```json
{"tool":"reverse_engagement","arguments":{"post_text":"A public post's text here","goal":"ask_question","tone":"curious","platform":"LinkedIn"}}
```

The output is a draft only; manually verify context, personalize it, and decide whether to post. Platform-specific discovery or publishing integrations are not implemented.

## Eleptical personal model

Eleptical is the name of the personal-model effort inside JARVIS. The current implementation is a local Ollama adapter around an existing open-weight model, plus reviewed-data preparation, an optional LoRA training script, a local smoke benchmark, and a cloud-GPU notebook. It is **not** a foundation model trained from scratch and has not been proven to outperform other models.

- [Eleptical training plan](docs/ELEPTICAL_TRAINING_PLAN.md)
- [Eleptical model card](docs/ELEPTICAL_MODEL_CARD.md)
- [Colab LoRA training notebook](notebooks/Eleptical_LoRA_Training.ipynb) — [open in Google Colab](https://colab.research.google.com/github/vivekshende812/JARVIS/blob/feature/jarvis-personal-model/notebooks/Eleptical_LoRA_Training.ipynb)
- [Starter dataset (30 examples, smoke test only)](data/eleptical-starter.jsonl)

The notebook must be started manually in Colab and needs an available GPU runtime. Its included dataset is intentionally small and only checks the training pipeline. Meaningful fine-tuning requires a larger, high-quality, licensed dataset and held-out evaluation. The optional GitHub Actions GPU workflow requires a separately registered self-hosted GPU runner; it does not provision paid cloud compute automatically. No model training or weight generation should be claimed until a run actually completes and its artifacts and evaluation metrics are inspected.

- [Open-model ecosystem and specialist routing roadmap](docs/ELEPTICAL_OPEN_MODEL_ECOSYSTEM.md)
- [Local multi-model router](eleptical_model_router.py) and [router unit tests](test_eleptical_model_router.py)

Eleptical's multi-model strategy keeps models separate and routes tasks to suitable installed specialists with fallback. It does not combine every open model's weights into one model. Model licenses, hardware requirements, and actual evaluation results must be checked before integration.


## GitHub knowledge discovery and local retrieval

Eleptical can discover a bounded sample of public GitHub repositories, collect selected documentation from repositories with allowlisted license metadata, and build a local SQLite FTS5 index. This is **not an exhaustive crawl of GitHub** and does not train model weights automatically.

- [GitHub discovery script](eleptical_github_discovery.py)
- [License-aware documentation collector](eleptical_github_knowledge.py)
- [Local knowledge index and search](eleptical_knowledge_search.py)
- [Knowledge-enabled local model router](eleptical_model_router.py)
- [Collection workflow](.github/workflows/eleptical-github-knowledge.yml)
- [Collection strategy and limits](docs/ELEPTICAL_WHOLE_GITHUB_STRATEGY.md)

To collect and index a bounded corpus, run the **Eleptical GitHub Knowledge Collection** workflow from the Actions tab. Its artifact includes the candidate-repository list, JSONL corpus, provenance manifest, and SQLite index. Then review the artifact and data licenses before using any content for training. The workflow only collects documentation; it does not download every repository, copy proprietary model weights, or fine-tune Eleptical.

A completed training run must still produce adapter artifacts and evaluation results. No trained weights are included in this repository at this stage.


### Common Crawl archive processing

For larger-scale public-web research, Eleptical can process **local Common Crawl WET files** into a bounded retrieval corpus; it does not download the full archive automatically.

- [WET processor](eleptical_commoncrawl_wet.py)
- [Usage and rights notes](docs/ELEPTICAL_COMMONCRAWL_WET.md)
- [WET processor tests](tests/test_eleptical_commoncrawl_wet.py)

Example:
```bash
python eleptical_commoncrawl_wet.py --input /path/to/file.warc.wet.gz --max-records 1000 --output data/commoncrawl_retrieval.jsonl
python eleptical_knowledge_search.py index --input data/commoncrawl_retrieval.jsonl --db data/eleptical_knowledge.sqlite
```

The collector marks source licenses as unverified and the output as retrieval-only pending rights review. A public-web archive is not blanket permission to train on every source. No crawl or model training is claimed to have run merely because these tools are present.


## Satellite imagery intelligence (planned/in development)

JARVIS is being extended toward public Earth-observation discovery. The initial supported direction is searching existing Sentinel-2 and Landsat scenes by an area bounding box, date range and cloud-cover threshold through a fixed public STAC catalog. Planned follow-on work includes map previews, licensed downloads, before/after comparisons and environmental analysis (vegetation, water/flood and land-cover change).

This is **not** live satellite video and does not command a satellite to take a new photograph. Scene availability, resolution, revisit timing, cloud cover and licensing vary. The feature is intended for area-level environmental analysis, not identification or tracking of people or private vehicles. See [ROADMAP.md](ROADMAP.md) for completion gates.


### On-demand commercial satellite tasking (provider-gated)

A Planet Tasking adapter is available behind the server-side `PL_API_KEY` secret: `satellite_tasking_quote` estimates contract/quota cost, `satellite_tasking_submit` submits a new collection order only when `confirm_cost=true` is supplied after explicit user cost approval, and `satellite_tasking_status` checks order/capture progress. Planet high-resolution tasking requires an eligible commercial contract and may incur charges. A submitted order is not an instantaneous photo: satellite scheduling, weather, collection opportunity, downlink and processing determine capture/delivery time. Never put the API key in browser code or commit it to Git. The feature is unavailable until an authorized Planet account and secret are configured; the authenticated quote/approval/status UI and end-to-end live capture validation remain pending. See the [Planet Tasking API documentation](https://docs.planet.com/develop/apis/tasking/).


## Free-first network manager

JARVIS includes an allow-listed `free_network_status` and `free_network_diagnostics` tool. It reports OS-visible interface names, makes short TCP reachability probes to fixed public endpoints, and distinguishes reachable internet, a local-network/captive-portal possibility, and no detected route. It does not scan Wi-Fi networks, collect passwords, change network settings, run shell commands, or start paid services. Interface type is a best-effort guess from OS interface names.

This is **not** free satellite internet: satellite access still requires a compatible terminal/device and an authorised provider service. The web UI includes a Network Manager panel that calls the authenticated diagnostics tool; it also displays the browser's online/offline hint. The existing Online/Offline mode switch controls whether cloud chat/tools are used; offline mode does not imply that local AI inference is installed. The manager can detect a network supplied by a satellite terminal if the operating system exposes it, but cannot activate a satellite connection. Offline/local JARVIS functionality remains available only to the extent supported by the installed client and local model setup.


## Android nearby offline mesh chat

The Android client now includes an initial Nearby Connections based local text-chat screen. Compatible JARVIS Android devices can advertise/discover nearby peers, connect using the P2P Cluster strategy, send text to connected peers, and relay messages across currently connected peers with duplicate-ID suppression. This works without internet while the devices remain nearby and the app is active. It is not satellite internet. Background relay, durable store-and-forward, attachments, Nostr synchronization, geohash rooms, identity/key management, and real-device interoperability testing are not yet complete. See [docs/NEARBY_MESH_CHAT.md](docs/NEARBY_MESH_CHAT.md).


## Entertainment & Community Hub

The web/Android WebView interface includes a browser-local entertainment workspace for user-supplied lawful media links and local files. It supports a personal catalogue (movies, series, anime, shorts, live/radio, podcasts and documentaries), search/category filtering, favourites, watch history with resume position for compatible direct media URLs, local audio/video playback, optional VTT/SRT subtitles, and a kids-mode filter for items the user explicitly tags `18+`, `adult`, `mature`, or `nsfw`. It also includes a local community board with rooms, posts, likes, comments and sharing.

**Scope and limitations:** catalogue and community data are stored in the current browser's local storage; they are not synced to an account or other users. Local media is played from a temporary browser object URL and is not uploaded or persisted by this hub. Direct stream playback depends on browser codecs and provider CORS/DRM/terms; this feature does not scrape catalogues, bypass subscriptions/DRM/geo-blocks, or provide pirated media. For production multi-user rooms, server-side authentication, moderation, database storage and abuse controls are still required. See [docs/ENTERTAINMENT_HUB.md](docs/ENTERTAINMENT_HUB.md).
