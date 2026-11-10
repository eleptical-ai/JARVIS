# Eleptical Storage Manager (Windows / local sync folder)

This utility prepares the `ELEPTICAL_AI` directory structure and can create a SHA-256 inventory.
It does **not** connect to TeraBox's private endpoints and does not upload, download,
delete, or overwrite user files.

## 1. Choose the correct local folder

If you install and sign in to the official TeraBox desktop client, check its settings
for the actual synchronized/local folder. Use that exact path only if the client
explicitly supports syncing that folder. Do not assume that a browser-only TeraBox
account creates a local sync directory.

If you do not have a synced folder, the tool defaults to:
`%USERPROFILE%\ELEPTICAL_AI`

## 2. Preview

Open Command Prompt in the repository and run:

```cmd
python scripts\eleptical_storage_manager.py --root "%USERPROFILE%\ELEPTICAL_AI" --dry-run
```

## 3. Create folders

After checking the preview:

```cmd
python scripts\eleptical_storage_manager.py --root "%USERPROFILE%\ELEPTICAL_AI"
```

Replace the path with the actual TeraBox-synced `ELEPTICAL_AI` path if one exists.

## 4. Build an integrity inventory

```cmd
python scripts\eleptical_storage_manager.py --root "%USERPROFILE%\ELEPTICAL_AI" --inventory
```

The report is written to `08_Evaluation/storage_inventory.json`. It contains relative
paths, sizes, and SHA-256 hashes. Review it before sharing because file names may be
sensitive.

## Safety

- No credentials, cookies, OTPs, or tokens are requested or stored.
- No network calls are made.
- No files are deleted or overwritten.
- The script skips symbolic links when inventorying files.
- Keep model checkpoints and datasets private; do not publish them in Git.
