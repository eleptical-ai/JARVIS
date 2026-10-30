# JARVIS Roadmap

This roadmap tracks completion evidence, not just implementation. A checked item means the stated work has been completed; deployment and device checks remain separate.

## Current verified snapshot — 2026-10-22

- [x] AppDeploy JARVIS web dashboard is deployed and reports ready at https://jarvis-zv7efv.v2.appdeploy.ai/; latest QA snapshot reported no frontend or backend errors.
- [x] Latest main-branch JARVIS tests passed on commit `d482d3a73724ca5cf3567eab2d50e99515c4f070` (Actions run [39812270016](https://github.com/vivekshende812/JARVIS/actions/runs/39812270016)).
- [x] Latest Python and Excel checks passed on the same commit (Actions run [39812269820](https://github.com/vivekshende812/JARVIS/actions/runs/39812269820)).
- [x] Android debug APK built successfully and artifact downloaded from Actions run [39812269555](https://github.com/vivekshende812/JARVIS/actions/runs/39812269555). The Android client now opens the active AppDeploy dashboard. Device installation/runtime test remains pending.
- [x] Windows desktop installer built successfully and artifact downloaded from the same Actions run [39812269555](https://github.com/vivekshende812/JARVIS/actions/runs/39812269555). The Windows client now opens the active AppDeploy dashboard. Target-PC installation/runtime test remains pending.
- [x] Repaired Android SDK CI setup after identifying a broken-pipe exit during SDK license acceptance; corrected workflow successfully built the APK.
- [x] Hybrid AI router is merged from [PR #16](https://github.com/vivekshende812/JARVIS/pull/16): local Ollama plus optional hosted Gemini, Groq, OpenRouter, and Mistral routes; optional OpenAI, Claude, and DeepSeek; ordered automatic failover.
- [x] Render blueprint defaults use `AI_PROVIDER=hybrid` and `JARVIS_AI_FREE_ONLY=true`; local Ollama remains explicit opt-in for cloud deployments.
- [x] AppDeploy GitHub overview now uses a server-side encrypted `GITHUB_TOKEN`, reports an honest not-configured state, and does not fabricate private repository statistics. GitHub token entry is still pending, so live private-repository metadata is not yet connected.
- [ ] **Blocking release issue (tracked in [issue #15](https://github.com/vivekshende812/JARVIS/issues/15)):** prior live cloud smoke checks found HTTP 502/503 from the upstream AI provider. Configure a valid server-side provider key, verify model/quota, and rerun the live smoke workflow. Never paste or commit API keys.
- [ ] Complete secure GitHub token entry and verify private repository read access with least-privilege permissions. Never paste the token into chat.
- [ ] Install and smoke-test the APK on a real Android device and the Windows installer on a target PC.
- [ ] Verify deployed web UI/API, memory, document analysis, reverse-engineering tool, and reverse-engagement draft flow end-to-end.

## 1. Stabilize the existing project

- [x] Add and pass local HTTP regression tests for missing API-token configuration, malformed JSON, and CORS allow-list behavior (PR #10).
- [x] Fix DuckDuckGo web-search result whitespace normalization and verify the regression test in GitHub Actions.
- [ ] Verify deployed cloud health, authentication, CORS, rate limits, and AI-provider configuration.
- [ ] Test web chat, memory behavior, allow-listed tools, and document analysis.
- [ ] Keep risky actions behind explicit approval; do not expose arbitrary shell or code execution.

## 2. Validate client builds

- [x] Produce Android debug APK and Windows EXE build artifacts.
- [ ] Install and smoke-test the Android debug APK on a real device.
- [ ] Install and smoke-test the Windows desktop EXE on a target PC.
- [x] Document installation, configuration, troubleshooting, and known limitations.
- [ ] Verify voice capture, speech recognition, spoken responses, and immediate stop commands, including Hindi/Hinglish variants.

## 3. Improve the assistant experience

- [ ] Improve conversational memory with clear user control over what is stored.
- [ ] Improve voice reliability and interruption/stop-command priority.
- [x] Add clearer web-chat error messages for known upstream provider outages.
- [ ] Add regression tests for frontend provider-error messaging and broader connection/quota states.
- [ ] Add regression tests for core workflows and supported languages.

## 4. Reverse Engineering Tool

**Status:** Static-analysis tool is registered and has regression coverage; deployed UI/API verification remains pending.

- [x] Add bounded static file triage for caller-supplied files up to 5 MiB.
- [x] Detect common file signatures, calculate SHA-256/MD5 hashes, list bounded printable strings, and preview ZIP/APK metadata without executing the sample.
- [x] Register the tool in the allow-listed registry.
- [x] Add regression tests for basic analysis and invalid base64 input.
- [ ] Verify the deployed API and web UI expose and invoke the tool end-to-end.
- [ ] Consider PE sections/imports and DEX/ELF metadata only with bounded parsers and tests.

## 5. Reverse Engagement Tool

**Status:** Safe suggestion-only prototype is registered and unit-tested. Platform integrations, live discovery, and publishing are not implemented.

Goal: discover relevant conversations or communities and help prepare thoughtful, user-approved engagement, not spam.

- [x] Accept user-supplied public-post text and generate reply suggestions/engagement plans without posting.
- [x] Add unit and local HTTP regression coverage for suggestion-only behavior and invalid input.
- [ ] Implement platform-specific discovery only through official APIs and in accordance with platform rules.
- [ ] Target platforms: Instagram, YouTube, and LinkedIn; confirm API permissions/availability for each integration.
- [ ] Require explicit user review and confirmation before sending any post, comment, follow, or message.
- [ ] Add rate limits, duplicate-action prevention, audit logs, and a clear pause/stop control.
- [ ] Verify deployed `/api/tools` and `/api/tools/run` paths end-to-end.
- [ ] Add tests for consent, permissions, rate limits, errors, and stop behavior.

## 6. OpenAI Platform: Deep Research + Thinking

**Status:** Responses adapter, explicit research routing, citation extraction, mocked tests, and CI/deployment build checks are merged to `main`; live provider verification remains incomplete.

- [x] Add a dedicated OpenAI Responses API adapter while preserving existing provider modes.
- [x] Add configurable reasoning effort with basic validation.
- [x] Add explicit research mode with hosted web search and source citation extraction.
- [x] Test mocked success, missing keys, invalid reasoning effort, HTTP authentication failures, citations, quota/rate-limit responses, timeouts, malformed payloads, and oversized responses.
- [ ] Configure a valid server-side OpenAI API key and model if selecting this provider; never commit keys or bundle them into clients.
- [ ] Verify live chat and research requests against the selected provider/model.
- [ ] Bound tool calls, response sizes, rate limits, and per-request cost.
- [ ] Document API billing/quotas and rollback steps.

## 7. Release readiness

- [x] Main-branch Python regression and Python/Excel checks passed on the current merge.
- [x] Android debug APK and Windows EXE artifacts built successfully.
- [ ] Resolve live AI provider failure and pass the live cloud smoke test.
- [ ] Verify deployment and end-to-end behavior; a passing build alone is insufficient.
- [ ] Check secret handling and ensure API keys/tokens are not committed.
- [ ] Test supported clients on real target devices.
- [ ] Publish a release checklist and list experimental features.

## Definition of “complete”

JARVIS is release-ready only after automated checks pass, live cloud chat works, the deployed web/API flows are verified, and supported clients are tested on target devices. Features dependent on external provider keys, platform approvals, or quotas must be clearly documented.


## Satellite Imagery Intelligence

**Status:** Initial public-catalog discovery tool is proposed/in development. It does not task satellites or provide live video.

- [ ] Add a bounded search tool for existing public Sentinel-2 and Landsat scenes using a fixed STAC catalog endpoint.
- [ ] Search by area bounding box, date range, collection and maximum cloud cover; return scene dates, coverage metadata and HTTPS asset links.
- [ ] Add map preview, scene thumbnails, imagery download, and before/after comparison only after format, licensing, storage and size handling are implemented.
- [ ] Add environmental analysis workflows: vegetation/NDVI, water/flood extent, burn scars, land-use and construction change, with uncertainty and source attribution.
- [ ] Add resolution, revisit, cloud-cover and acquisition-date disclosures; no real-time or guaranteed tasking claims.
- [ ] Keep analysis at area/environment level; do not identify or track individuals, private vehicles or sensitive personal activity.
- [ ] Add tests for bbox/date validation, response limits, URL scheme filtering, provider errors and mocked scene metadata.
- [ ] Verify the authenticated API, map UI, downloads, licensing and deployment end-to-end.

**Data-source scope:** start with public Earth-observation catalogs such as Element 84 Earth Search (Sentinel-2/Landsat). Additional NASA/USGS catalogs and commercial tasking providers require separate API/license review. Commercial satellite tasking may cost money and requires provider authorization.


### Commercial on-demand satellite capture

- [ ] Configure an authorized Planet Tasking contract and store `PL_API_KEY` only in the deployment secret manager.
- [ ] Verify quote endpoint, contract quota, permitted AOI, product availability and pricing with a real authorized account.
- [ ] Build authenticated UI showing the quote and requiring a separate explicit user approval before any paid order is submitted.
- [ ] Submit an order only after approval; show order ID, provider status, scheduled/capture time when supplied, and expected delivery caveats.
- [ ] Poll order/capture status safely and display delivered imagery with provider licensing and attribution.
- [ ] Test against provider sandbox/mocks and verify a real authorized end-to-end capture before marking complete.

**Reality check:** provider tasking is an order request, not a command that guarantees an immediate photograph. Planet documents scheduling, collection, downlink and delivery stages; commercial access requires a Planet API key/contract. No live capture or paid order is claimed by this adapter alone.


## Free-first network and offline operation

- [x] Add a dependency-free network status/diagnostics module with bounded fixed-endpoint probes and no credential collection.
- [x] Register allow-listed online/offline status and diagnostics tools.
- [x] Add mocked regression tests and compile coverage.
- [x] Add a web Network Manager panel and retain the Online/Offline mode control; diagnostics use the authenticated tool API and browser online hint. Mobile client control remains pending.
- [ ] Verify on Windows, Android, Linux and macOS; interface naming and mobile OS permissions may differ.
- [ ] Verify offline chat with a locally installed lightweight model; do not download large models automatically.
- [ ] Detect and display an OS-connected satellite terminal as an ordinary network interface where the platform exposes it; never claim free satellite access or provider activation.


## Nearby offline mesh messaging

- [x] Add Android Nearby Connections dependency and permission declarations.
- [x] Add native Android screen for nearby advertising/discovery and text chat.
- [x] Add relay fan-out to currently connected peers with bounded message-ID de-duplication.
- [x] Add Android pull-request build workflow.
- [ ] Add durable encrypted local message storage and identity/key verification.
- [ ] Add attachments, contact/DM/group UX, geohash rooms, and Nostr relay synchronization.
- [ ] Add background operation with Android foreground-service and battery/privacy review.
- [ ] Test on multiple physical Android devices and verify delivery/relay behavior under disconnect/reconnect.
- [ ] Assess iOS interoperability separately; Google Nearby Connections is not a universal cross-platform mesh protocol.

**Status:** initial Android peer-chat implementation only; not full Bitchat feature parity. See [docs/NEARBY_MESH_CHAT.md](docs/NEARBY_MESH_CHAT.md).


## Entertainment and community hub

- [x] Add browser-local media catalogue for user-supplied legal links across movie/TV/anime/short/live/audio/documentary categories.
- [x] Add search, category filters, favourites, watch history and resume position for supported direct media URLs.
- [x] Add local audio/video playback and VTT/SRT subtitle loading.
- [x] Add kids-mode filtering for user-tagged mature content.
- [x] Add local community rooms, posts, likes, comments and share action.
- [x] Serve the new hub module through the cloud gateway and expose it in the Android WebView UI.
- [ ] Add authenticated server-side catalogue sync and multi-device watch progress.
- [ ] Build moderated multi-user community backend with user accounts, reporting, spam controls and privacy settings.
- [ ] Add licensed metadata/catalogue provider integrations and playback rights validation.
- [ ] Add secure offline downloads for provider-authorised downloadable files and storage management.
- [ ] Add automated browser tests and Android device playback/interoperability tests.

**Status:** local browser implementation only. It does not provide a licensed streaming catalogue, global social network, DRM playback, or guaranteed offline streaming. See [docs/ENTERTAINMENT_HUB.md](docs/ENTERTAINMENT_HUB.md).


## Authorised SMS inbox

- [x] Add server-side, read-only Twilio integration for account-owned phone numbers.
- [x] Add owned-number listing and inbound SMS retrieval with exact ownership verification.
- [x] Keep provider credentials out of browser/client code; use bounded HTTPS requests and response sizes.
- [x] Register the SMS tools in the authenticated JARVIS tool catalog and add mocked regression tests.
- [ ] Configure server-side Twilio credentials and verify against an account-owned test number.
- [ ] Add an SMS inbox UI with explicit sensitive-content warnings and retention controls.
- [ ] Review any number-rental provider separately; require clear pricing, legal availability and explicit approval before any paid provisioning.

**Status:** implementation is read-only and provider credentials are not configured/verified. It does not rent numbers, send SMS, use public/shared OTP pools, or automate third-party verification. See [docs/SMS_INBOX.md](docs/SMS_INBOX.md).
