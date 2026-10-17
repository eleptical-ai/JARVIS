# JARVIS on Windows — practical quick start

This guide covers the repository's **portable desktop EXE**. It is not a signed installer and does not install a Windows service.

## 1. Download the latest Windows build

1. Open [JARVIS GitHub Actions](https://github.com/vivekshende812/JARVIS/actions/workflows/build-clients.yml).
2. Open the newest **Build JARVIS clients** run with a green check mark.
3. In **Artifacts**, download `jarvis-windows-exe`.
4. Extract the ZIP to a folder you control, for example `Documents\JARVIS`.
5. Run `JARVIS.exe`.

The artifact is available only to accounts with access to this private repository and can expire. Always prefer the newest successful run, not an old saved EXE.

## 2. First launch and connection check

The desktop client defaults to the configured JARVIS cloud URL. It needs an internet connection and a working server-side AI provider for general AI chat.

1. In a browser, open the server's health endpoint: [JARVIS health check](https://jarvis-cloud-0s16.onrender.com/api/health).
2. Confirm that the page returns JSON and reports the service as online. The `ai_configured` field indicates only whether a key is configured; it does **not** prove that the provider quota is available or free.
3. Open `JARVIS.exe`, send a harmless test message such as `Namaste JARVIS, introduce yourself in one sentence.`
4. If chat fails, note the exact error in the app. A server/provider configuration or quota issue cannot be fixed by reinstalling the EXE alone.

If the default server changes, use an HTTPS base URL without a trailing slash. HTTP is accepted only for localhost development; do not send private messages to a server you do not control.

## 3. Available desktop tools

- Open a small allow-list of Windows apps, after confirmation.
- Open allow-listed HTTPS websites, after confirmation.
- Send a limited keyboard shortcut to the currently focused window, after confirmation. Check which window has focus first.
- Read a bounded preview of XLSX/XLSM/CSV/DOCX/TXT/MD files.
- Edit one cell in an XLSX workbook after confirmation; JARVIS creates a timestamped backup first. Formula-like values are stored as text. XLSM files are read-only.
- OCR supported image files if the Tesseract OCR engine and requested language data are installed.
- Record feedback and review local improvement suggestions from **Self-improvement**; this does not auto-edit code or upload feedback.

The cloud chat does not gain arbitrary shell, PowerShell, Python, or unrestricted remote-control access from these local tools.

## 4. Recursive self-improvement

Use **Self-improvement** in the desktop app to save concise feedback under accuracy, usability, speed, voice, tools, or other. The journal is stored locally at `%USERPROFILE%\\.jarvis\\self_improvement.json` unless `JARVIS_IMPROVEMENT_FILE` overrides it. It keeps at most 200 entries, with up to 2,000 characters per entry. Do not enter passwords, API keys, tokens, or private documents. The review only suggests improvements; source code changes require a separate review, backup, and tests.

## 5. OCR setup (optional)

The packaged EXE includes Python OCR wrappers and image libraries, but **does not include the external Tesseract executable or its language data**. To enable OCR, install Tesseract from a trusted source and ensure it is on PATH. Hindi OCR requires Hindi language data; `eng+hin` fails if either language pack is missing.

## 6. Free-first and privacy notes

- No paid plan or billing is required to download/run the EXE itself.
- Cloud AI calls depend on the server's configured provider. Free quotas may be limited or change; never assume unlimited free use.
- This repository's public-chat endpoint may be rate-limited. If a provider quota is exhausted, chat may stop working until quota resets or a valid alternative is configured.
- Do not put API keys or `JARVIS_API_TOKEN` into source files, screenshots, public issues, or chat messages.
- Use sample documents first. Keep backups before editing important workbooks.
- The Windows EXE is unsigned, so Windows SmartScreen may warn. Only run a build downloaded from your trusted private repository after reviewing the workflow/source.

## 7. Troubleshooting

- **EXE does not open:** download the latest successful artifact and extract the ZIP fully before running it.
- **SmartScreen warning:** verify the download came from your private repository and inspect the Actions run before deciding whether to continue.
- **Chat says provider not configured / returns a server error:** check the health endpoint and hosting-provider logs/quota; reinstalling the desktop client will not fix server configuration.
- **OCR engine missing:** install Tesseract separately and restart JARVIS.
- **Office preview/edit support missing:** use the latest EXE artifact from the updated Windows build workflow.
- **Need to report a bug:** capture the exact error text and remove personal data, API keys, and tokens before sharing it.

## What CI can and cannot prove

The Windows workflow packages the client and checks that the EXE exists and is a plausible size. Python unit tests cover the allow-listed Windows-tool logic. CI cannot prove that the EXE launches correctly on your individual PC, that your local Office files behave as expected, or that the remote AI provider will remain available/free.
