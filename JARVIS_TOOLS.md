# JARVIS Tool Registry

This is the first integrated tool layer for the existing stdlib-only JARVIS cloud service. It is deliberately allow-listed: it does not run shell commands, arbitrary Python, file mutations, or OS actions.

## Automated API smoke tests

`test_jarvis_cloud_api.py` starts the HTTP handler on an ephemeral localhost port and checks the health endpoint, bearer-token protection, registered calculator execution, rejection of unknown tools, document text extraction, and the document upload size limit. GitHub Actions compiles the cloud server and runs both the tool-registry and cloud API test suites. The tests are configured in CI; passing status must be checked in the Actions run after a commit.

## Authentication

Use the configured `JARVIS_API_TOKEN` as a bearer token for protected endpoints:

`Authorization: Bearer YOUR_JARVIS_API_TOKEN`

Do not put the token in a public web page, repository, or APK source code.

## List tools

`GET /api/tools`

Returns the registered tool names, descriptions, and expected input shapes.

The root web interface (`/`) now includes a **Toolbox** panel. Enter the server API token in the document panel, choose **Load tool catalog**, select a registered tool, provide its arguments as a JSON object, and choose **Run selected tool**. Results are displayed as JSON. The UI only exposes tools returned by the server's allow-listed registry; it does not enable shell commands or arbitrary OS actions.

## Run a tool

`POST /api/tools/run`

JSON body examples:

```json
{"tool":"calculator","arguments":{"expression":"(12 + 8) * 3"}}
```

```json
{"tool":"unit_convert","arguments":{"value":1,"from":"km","to":"m"}}
```

```json
{"tool":"text_stats","arguments":{"text":"JARVIS is online. Hello!"}}
```

```json
{"tool":"json_format","arguments":{"json":"{\"ok\":true}"}}
```

```json
{"tool":"url_validate","arguments":{"url":"https://example.com/path"}}
```

```json
{"tool":"text_sha256","arguments":{"text":"sample"}}
```

`date_time` takes an empty arguments object.

## Full-web search adapter

`web_search` queries the public DuckDuckGo HTML search endpoint. Example request:

```json
{"tool":"web_search","arguments":{"query":"SSC CGL 2026 official notification","limit":5}}
```

This provider adapter requires outbound internet access from the deployed server. It is subject to provider markup/availability changes and is not a guarantee of exhaustive or authoritative results. Verify important facts against primary sources. No user-supplied destination URL is fetched by this tool.

## Search

`wiki_search` searches Wikipedia through its public MediaWiki API. Example:

```json
{"tool":"wiki_search","arguments":{"query":"Chhattisgarh","limit":5}}
```

This is an encyclopedia search adapter, **not yet a general-purpose web search engine**. Results are fetched at request time; the tool does not crawl or download arbitrary URLs.

## Chat command routing

In the authenticated chat endpoint, explicit commands such as `search: SSC CGL 2026 official notification`, `web search: Chhattisgarh latest news`, or `search web for Python tutorials` route to the registered web search tool and return structured results. This depends on the hosting server's outbound internet and the search provider's current availability.

## Document API

Both endpoints require the configured bearer token:

- `POST /api/documents/extract` — extract text and return a bounded preview.
- `POST /api/documents/analyze` — extract text and ask the configured AI provider for a summary and key points.

Example body (Base64 is used to transport file bytes):

```json
{"filename":"notes.txt","content_base64":"SGVsbG8gSkFSVklT"}
```

Analysis requires a working AI provider configuration. Files are limited to about 1 MB; scanned PDF OCR is not supported.
The web interface at `/` now includes a document upload panel. Enter the API token there to call these protected endpoints; the browser stores it in session storage for that tab session, not in the repository. The token is still sent to the JARVIS server in the Authorization header.

## Document extraction

`document_extract` accepts a Base64-encoded file and a filename extension, with a 1 MB input limit. Supported formats: TXT, Markdown, CSV, JSON, log, XML, HTML, DOCX, and best-effort text-based PDF. Example:

```json
{"tool":"document_extract","arguments":{"filename":"notes.txt","content_base64":"SGVsbG8gSkFSVklT"}}
```

The returned extracted text is capped. PDF support is best-effort and is **not OCR**; scanned/image-only PDFs may return no text. This tool does not save uploads to disk. Do not upload secrets or sensitive documents to an untrusted deployment.
For archive safety, DOCX document XML is limited to 5 MB after decompression, and compressed PDF streams have a bounded extraction size. These limits reduce resource-exhaustion risk but are not a substitute for reviewing untrusted uploads.

## Current tools

- `calculator`: bounded arithmetic expression evaluator.
- `date_time`: server-local date, time, and timezone.
- `text_stats`: basic text statistics.
- `json_format`: JSON validation and pretty-printing.
- `url_validate`: parse/validate HTTP(S) URL; does not make a network request.
- `unit_convert`: length, mass, volume, and time conversions.
- `text_sha256`: SHA-256 digest for text.
- `wiki_search`: Wikipedia article search; limited to encyclopedia results.
- `web_search`: general web search through DuckDuckGo public HTML results.
- `csv_inspect`: parse a supplied CSV string, return headers, row count, and first 10 rows (up to 500 rows).
- `document_extract`: extract text from bounded common text formats, DOCX and best-effort text PDFs; no OCR.

## Deployment checks

The Render build command compiles the Python modules and runs `test_jarvis_tool_registry.py`. A successful Git commit does not itself prove that Render deployed successfully; check the hosting build and the live health endpoint after deployment.

## Planned integration areas

Web search, browser automation, document/OCR/PDF processing, speech input/output, image/media generation, Office integrations, GitHub coding workflows, and mobile/desktop device actions need separate adapters, provider credentials or runtimes, and feature-specific permission checks. They are not claimed as active merely because they appear on this roadmap.


## Consent-based device pairing API (foundation)

The cloud gateway now exposes a **single-owner** device-pairing flow protected by the existing `JARVIS_API_TOKEN` owner bearer token. This is pairing and device inventory only; it does **not** execute commands, control screens, read/write clipboard or files, or launch apps.

- `POST /api/devices/pairing-code` — owner-authenticated. Body:
  `{"requested_capabilities":["app_launch","ui_automation"],"approved_capabilities":["app_launch"]}`.
  The server returns a one-use code valid for five minutes by default. Only the owner's approved subset is granted.
- `POST /api/devices/pair` — device exchange; no owner token, but requires the one-use code, Android/Windows platform, and is rate-limited by client IP. The device credential is returned once; store it securely on the device.
- `GET /api/devices` — owner-authenticated device inventory. Credentials and credential hashes are never returned.
- `POST /api/devices/revoke` — owner-authenticated. Body: `{"device_id":"..." }`; revocation clears the credential hash and all capabilities.

Example pairing exchange body:
`{"code":"ONEUSECODE","name":"My Android","platform":"android"}`

**Storage warning:** without `JARVIS_DEVICE_REGISTRY_PATH`, the registry is process-local and is lost on service restart. Set that variable only to a private file path on durable storage (for example, a properly secured persistent disk). The current Render free service configuration does not attach a persistent disk. This registry is single-owner because the gateway currently uses one shared API bearer token; it is not a multi-user account system.

**Not yet implemented:** Android/Windows companion agents, device-authenticated command channel, UI/screen/clipboard/file/media operations, approval prompts in the app, pause/cancel controls, and real-device validation. Never treat pairing success as proof of remote control.
