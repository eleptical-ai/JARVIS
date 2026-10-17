# JARVIS Developer Utilities

These local utilities are free-first. They do not call an AI provider, upload project files, enable billing, or automatically edit source code.

## Local diagnostics

From the repository root:

```powershell
python jarvis_diagnostics.py
```

## Compare two local project copies

```powershell
python jarvis_project_diff.py "C:\\path\\to\\JARVIS-old" "C:\\path\\to\\JARVIS-new"
```

Add `--json` for machine-readable output. The comparison uses SHA-256 hashes, lists added/changed/removed files, ignores common generated folders, skips files over 20 MiB, and never modifies either copy. Review paths before sharing reports.

## Safe self-improvement cycle

1. Record a specific issue in the desktop Self-improvement panel.
2. Turn repeated feedback into a regression test or a proposed small change.
3. Review the diff and make a backup.
4. Run automated tests and client build checks.
5. Merge only after review. Keep approval and security controls enabled.

The self-improvement journal suggests improvements; it does not autonomously rewrite source code. Never commit API keys, bearer tokens, or private data.
