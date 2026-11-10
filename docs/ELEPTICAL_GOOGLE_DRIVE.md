# Eleptical Google Drive (free-first)

This integration is a **read-only staging importer**, not a training service. It uses the Google Drive API over HTTPS and Python's standard library; no paid SDK or cloud compute is required.

## Safety and cost

- Select one explicit Drive folder ID. The importer does not scan the entire account.
- OAuth access is read-only. Use a Google OAuth client with the Drive read-only scope `https://www.googleapis.com/auth/drive.readonly`; do not use service-account credentials to bypass user consent.
- Supply a short-lived OAuth access token through `ELEPTICAL_GOOGLE_DRIVE_ACCESS_TOKEN` at runtime. Never commit tokens, client secrets, refresh tokens, or downloaded private data.
- Only text/plain, Markdown, CSV, JSON, JSONL, Google Docs, and Google Sheets are accepted. Each file is limited to 5 MiB; listing is capped at 20 pages.
- Imported content is deduplicated by SHA-256 and written to a local JSONL staging file. License is marked `UNVERIFIED_USER_CONTENT`; every row has `training_eligible: false` and `review_required: true`.
- **No model training starts automatically.** Review ownership, privacy, consent, and license before separately curating a training dataset.
- This does not provision cloud GPUs, paid APIs, or extra Drive storage.

## Setup

1. In Google Cloud Console, create/select a project and enable the Google Drive API.
2. Configure an OAuth consent screen and create an OAuth client for your local application.
3. Obtain an access token with the read-only Drive scope after the account owner grants consent. Do not paste the token into chat or commit it.
4. Copy the ID of the specific Drive folder you want Eleptical to read.
5. Set the token in your local shell and run:

```powershell
$env:ELEPTICAL_GOOGLE_DRIVE_ACCESS_TOKEN = "YOUR_SHORT_LIVED_ACCESS_TOKEN"
python eleptical_google_drive.py --folder-id "YOUR_FOLDER_ID" --output data/eleptical_drive_staging.jsonl
```

The importer prints a small summary only. The output file may contain private material: keep it local, do not commit it, and inspect it before using any indexing/training pipeline. Rotate/revoke the OAuth token when finished.

## Tests

```bash
python -m unittest -v test_eleptical_google_drive
python -m py_compile eleptical_google_drive.py test_eleptical_google_drive.py
```

Tests mock all HTTP requests; they do not require a Google account, network access, or paid resources.

## Current limitations

- OAuth consent/token acquisition is intentionally user-controlled and is not automated by this importer.
- Google Drive connector availability inside ChatGPT may differ from API access in the JARVIS application.
- Google Docs and Sheets are exported as plain text/CSV; formatting, comments, formulas, and embedded media are not preserved.
- Importing data does not train model weights. A separately reviewed, licensed dataset and compatible training compute are required.
