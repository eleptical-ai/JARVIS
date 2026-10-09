# JARVIS

Personal AI assistant project by Vivek Shende.

## Current imported baseline

The initial source archive is `JARVIS_Agent_Core_V3.zip` and contains:
- `jarvis_agent_core_v3.py` — standard-library HTTP API with `/api/health`, `/api/chat`, and `/api/approve`.
- `test_agent_core_v3.py` — basic tests for health, calculator, approval gate, system time, and degraded mode.

## Important status

This is an early local-core baseline, **not yet an online deployment**. It expects a reachable local Ollama server by default (`http://127.0.0.1:11434`). Before public hosting, add authentication, restrict CORS, configure a cloud model provider using server-side secrets, and run tests in the deployment environment. The approval endpoint records approval only; it does not execute OS actions.

## Planned next milestones

1. Import source and test files as separate tracked files.
2. Harden the API for internet-facing use.
3. Add a cloud-model adapter and deployment configuration.
4. Add a hosted web interface.
5. Build an Excel 2021 Office Add-in task pane and manifest.
6. Run automated tests and document deployment steps.
