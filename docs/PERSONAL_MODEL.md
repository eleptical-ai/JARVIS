# Eleptical (local-first)

## What this adds

- A JARVIS-specific persona and bounded user-approved context.
- Local inference through Ollama; no silent cloud fallback.
- Configurable model via JARVIS_PERSONAL_MODEL or OLLAMA_MODEL (default qwen2.5:3b) and endpoint via OLLAMA_BASE_URL (default http://127.0.0.1:11434).
- Safe error messages, input limits, and mocked HTTP tests.

**Important:** this is Eleptical's own model configuration/adapter and personality, not a foundation model trained from scratch. It uses a selected open-weight base model. Fine-tuning needs a reviewed dataset, compatible hardware, evaluation, and a separate training workflow.

## Quick start

1. Install Ollama from https://ollama.com/download.
2. On an 8 GB RAM PC with integrated graphics, start with `ollama pull qwen2.5:3b`. Performance depends on free RAM and other running apps; a smaller 1B–3B model is a practical starting point.
3. For the full JARVIS gateway, run `start_jarvis_free_local.bat` on Windows. It sets `AI_PROVIDER=eleptical`, enables only the local Ollama adapter, and binds the web server to localhost. Keep the terminal open.
4. Open `http://127.0.0.1:8080` in the same PC and use the generated session token as prompted by the launcher.
5. Optional settings: `OLLAMA_MODEL`, `OLLAMA_BASE_URL`, `ELEPTICAL_KNOWLEDGE_DB`, and `JARVIS_PERSONA`. The router chooses among installed specialists; if none of its recommended models are installed, it reports a local-unavailable error and does not silently use a cloud provider.

This CLI uses the local model directly. It is not automatically the model serving the public AppDeploy website: 127.0.0.1 means the computer running the process. The adapter accepts loopback Ollama endpoints only; do not expose Ollama's unauthenticated port to the public internet.

## Tests

Run `python -m unittest -v test_jarvis_personal_model.py`. Tests mock HTTP; they do not download a model or prove Ollama is installed. A real smoke test requires Ollama running locally and the model pulled.


## JARVIS provider selection

Set `AI_PROVIDER=eleptical` to make Eleptical the selected chat provider. This mode calls `eleptical_model_router.chat()` directly and is local-only. The gateway does not require a cloud API key in this mode, but Ollama must be running on the same machine and at least one compatible model must already be installed. Use `JARVIS_OLLAMA_ENABLED=true` and `OLLAMA_BASE_URL=http://127.0.0.1:11434`. Do not set this mode on Render/AppDeploy expecting it to reach Ollama on your personal PC; loopback refers to the server itself.
