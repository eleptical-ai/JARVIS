# JARVIS Personal Model (local-first)

## What this adds

- A JARVIS-specific persona and bounded user-approved context.
- Local inference through Ollama; no silent cloud fallback.
- Configurable model via JARVIS_PERSONAL_MODEL or OLLAMA_MODEL (default qwen2.5:3b) and endpoint via OLLAMA_BASE_URL (default http://127.0.0.1:11434).
- Safe error messages, input limits, and mocked HTTP tests.

**Important:** this is JARVIS's own model configuration/adapter and personality, not a foundation model trained from scratch. It uses a selected open-weight base model. Fine-tuning needs a reviewed dataset, compatible hardware, evaluation, and a separate training workflow.

## Quick start

1. Install Ollama from https://ollama.com/download.
2. On an 8 GB RAM PC with integrated graphics, start with `ollama pull qwen2.5:3b`. Performance depends on free RAM and other running apps; a smaller 1B–3B model is a practical starting point.
3. From the repository folder, run `python jarvis_personal_model.py`.
4. Optional settings: `JARVIS_PERSONAL_MODEL`, `OLLAMA_MODEL`, `OLLAMA_BASE_URL`, and `JARVIS_PERSONA`.

This CLI uses the local model directly. It is not automatically the model serving the public AppDeploy website: 127.0.0.1 means the computer running the process. A remote deployment needs a private authenticated bridge; do not expose Ollama's unauthenticated port to the public internet.

## Tests

Run `python -m unittest -v test_jarvis_personal_model.py`. Tests mock HTTP; they do not download a model or prove Ollama is installed. A real smoke test requires Ollama running locally and the model pulled.
