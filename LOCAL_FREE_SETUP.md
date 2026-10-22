# JARVIS: all-free local AI setup (Windows)

This setup avoids paid model APIs and targets a Windows PC with 8GB RAM and Intel integrated graphics. Start with the small `qwen2.5-coder:1.5b` model; inference will run mostly on the CPU. JARVIS and Ollama must run on the same computer. A free cloud host cannot access Ollama at `127.0.0.1` on your home PC.

## 1. Install prerequisites

1. Install Python 3.12 or a compatible recent version.
2. Install Ollama from https://ollama.com/download.
3. Open PowerShell and download/run a local model:

```powershell
ollama run qwen2.5-coder:1.5b
```

The first run downloads model files. It uses disk space, internet bandwidth, RAM/CPU, and electricity. With 8GB RAM and Intel integrated graphics, close heavy apps while running the model and expect slower responses than on a dedicated GPU. If memory is tight, try a smaller Ollama model.

## 2. Configure the JARVIS gateway

Open a second PowerShell window in the JARVIS repository. Set these environment variables for that window:

```powershell
$env:AI_PROVIDER = "hybrid"
$env:JARVIS_AI_FREE_ONLY = "true"
$env:JARVIS_OLLAMA_ENABLED = "true"
$env:OLLAMA_BASE_URL = "http://127.0.0.1:11434/v1"
$env:OLLAMA_MODEL = "qwen2.5-coder:1.5b"
$env:JARVIS_API_TOKEN = "replace-with-a-long-random-private-token"
$env:CORS_ALLOWED_ORIGINS = "http://127.0.0.1:8080"
python jarvis_cloud.py
```

Keep Ollama running in its own window. Keep the JARVIS gateway window open too.

## 3. Verify

Open `http://127.0.0.1:8080/api/health`. Then use the JARVIS web UI locally. Keep the API token private and do not expose this development server directly to the public internet.

## Free vs. not guaranteed free

- Local model inference has no provider API charge.
- Ollama/model downloads require internet once and consume storage, electricity, and device resources.
- Set `JARVIS_OLLAMA_ENABLED=true` to opt into local Ollama. With that setting and no hosted-provider keys, `JARVIS_AI_FREE_ONLY=true` uses local Ollama only. If you separately add keys for free-tier hosted providers, free-only mode can automatically fall back through Gemini, Groq, OpenRouter's free-model route, and Mistral. On cloud hosts, leave Ollama disabled unless the model server runs inside that same host. Those hosted free tiers have changing quotas, model availability, and rate limits; they are not guaranteed unlimited. OpenAI/Claude/DeepSeek paid-capable providers are excluded in free-only mode.
- Render/free cloud hosts do not provide a free path to your local PC's Ollama by default. For a fully no-API-fee setup, run the gateway locally unless you separately configure a properly secured machine you control.

## Troubleshooting

- If the model is missing, run `ollama run qwen2.5-coder:1.5b` first.
- If the gateway cannot connect, check that Ollama is running and the configured URL is correct.
- Model quality and speed depend on your hardware. A 1.5B model is a lightweight starting point, but speed and available context depend on your CPU and memory; complex coding and large codebases will be limited.
