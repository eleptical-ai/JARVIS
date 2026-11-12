# Free GPU provider plan for Freefield + JARVIS + ELEPTICAL (₹0 only)

This document turns the provider shortlist into an operational policy. Quotas are dynamic and account-specific; verify the provider dashboard immediately before each run. No provider is treated as an always-on production backend.

## Recommended roles

| Priority | Provider | Use in this project | Important boundary |
|---|---|---|---|
| 1 | Kaggle Notebooks | First choice for finite batch jobs: dependency checks, model compatibility tests, small evaluation runs, and offline artifact preparation | Interactive notebook sessions only; weekly quota and available GPU vary. Not a 24/7 API host. Never put private user data in public notebooks/datasets. |
| 2 | Google Colab Free | Manual fallback for one-off experiments and notebook-based validation | GPU type and limits are dynamic, not guaranteed; sessions disconnect and are not a durable backend. |
| 3 | Hugging Face Spaces ZeroGPU | Small public demo endpoints where the 5-minute daily free GPU quota is sufficient | Very short daily quota; unsuitable for sustained generation or training. Protect demos and avoid uploading private inputs. |
| 4 | Lightning AI Free | CPU-based development plus GPU jobs only when the account dashboard explicitly shows remaining included credits and no paid usage can occur | Promotional credit grants and eligibility can change. Do not add a card or enable pay-as-you-go for this project. |
| 5 | Paperspace Gradient Free | Optional experiment only if free instance availability is confirmed | Free notebooks may be public and shut down after a session limit; do not store secrets/private data. |
| Blocked | Modal, GCP, Azure, paid Colab, paid Lightning/Paperspace | Not used under the strict ₹0/no-billing policy | Even if a plan advertises free credits or a trial, usage beyond the included allowance can incur charges. |

## Execution design

1. Keep JARVIS/Render as the orchestration and user-facing control plane; it must not assume a notebook is permanently online.
2. Treat Kaggle/Colab as manually started, temporary workers. A job must checkpoint to a user-controlled artifact destination and report its run ID, status, hardware, and output checksum.
3. Use Hugging Face ZeroGPU only for a limited demo endpoint, not as the primary generation engine.
4. Never put JARVIS production secrets, Freefield tokens, personal files, or private training corpora in public notebooks or public datasets.
5. No background polling loop should keep a free notebook alive. No attempts to bypass session limits, quota controls, or provider terms.
6. Before any job: show the exact provider, account quota, expected run duration, storage destination, visibility, and data sent. If the dashboard does not prove the run is within free allowance, do not launch it.
7. If a worker disappears, resume from a checkpoint on the next user-started session; do not silently switch to a paid provider.

## Project work split

- CPU (JARVIS/Render/local): metadata parsing, Freefield app catalog indexing, prompt validation, job packaging, checksums, status tracking, and small unit tests.
- Free GPU notebook (manual opt-in): short model compatibility tests and small batch experiments; never a persistent service.
- Existing Freefield/ComfyUI server: only possible generation path if the user already has a reachable server and confirms its hosting has no charge. The current JARVIS connector remains read-only until this is configured and separately reviewed.

## Source links

- Kaggle notebooks: https://www.kaggle.com/docs/notebooks
- Kaggle efficient GPU use: https://www.kaggle.com/docs/efficient-gpu-usage
- Colab FAQ and dynamic limits: https://research.google.com/colaboratory/faq.html
- Hugging Face ZeroGPU quotas: https://huggingface.co/docs/hub/spaces-zerogpu
- Lightning AI pricing/credits: https://lightning.ai/pricing
- Paperspace free instances: https://github.com/Paperspace/Docs/blob/master/instances/instance-types/free-instances.md
- Modal pricing and overage details: https://modal.com/pricing

## Quota facts to avoid hard-coding

- Do not promise a fixed GPU model, weekly hours, session duration, or persistent storage unless the live account dashboard confirms it.
- Colab explicitly says free GPU availability and limits vary dynamically.
- Hugging Face currently documents a 5-minute daily quota for free accounts; this is a demo-sized allowance.
- Modal's Starter page currently advertises $30 monthly compute credits, but charges can apply when covered compute is exceeded or for excluded products. This is not equivalent to an unconditional no-billing guarantee.
- Paperspace's free-tier documentation says free notebooks are public and automatically shut down after six hours; treat that as a privacy and durability constraint.


## AI API providers and multimodal service catalogue

JARVIS/ELEPTICAL now has a provider discovery catalogue in `jarvis_ai_provider_catalog.py`. It groups LLM inference, image/video, speech, embeddings, vision/OCR, search, translation, music, safety, and local-model services. The catalogue is metadata only: a provider marked `catalog_only` is **not** installed, connected, or callable by JARVIS.

### Runtime-supported LLM routes

- Google AI Studio / Gemini
- GroqCloud
- OpenRouter (free-model route in free-only mode)
- Mistral
- Cloudflare Workers AI (requires account ID and API token)
- Cohere (evaluation-tier route requires explicit `JARVIS_ENABLE_COHERE_FREE_TIER=true`)
- Ollama (local, explicitly enabled)

Existing OpenAI, Anthropic Claude, and DeepSeek adapters remain available only outside free-only mode. The free-only router excludes them even if their keys are present.

### Additional configuration

- `CLOUDFLARE_ACCOUNT_ID`
- `CLOUDFLARE_API_TOKEN`
- Optional `CLOUDFLARE_AI_MODEL` (default `@cf/meta/llama-3.1-8b-instruct`)
- `COHERE_API_KEY` and explicit `JARVIS_ENABLE_COHERE_FREE_TIER=true`
- Optional `COHERE_MODEL` (default `command-r7b-12-2024`)

Cloudflare and Cohere account eligibility, model availability, free allowance, and data policies must be checked in the account dashboard before use. Cohere is evaluation/prototyping-oriented; it should not be assumed suitable for production. No account keys are stored in the repository.

### What "all free AI apps" means here

The public directory contains many unrelated services and categories. They cannot safely be enabled as one giant API fallback: some are local software, some are paid-per-generation, some are promotional-credit offers, and others are APIs with separate data/model licenses. The catalogue records candidates without activating them. Each additional service needs a working adapter, tests, verified current no-billing conditions, and an explicit data/privacy review before runtime enablement.

No service is guaranteed unlimited. No paid fallback, trial-credit spend, cloud GPU allocation, or automatic billing is enabled by this change. Run the provider-router and catalogue tests with:

```bash
python -m unittest -v test_jarvis_multi_model_router test_jarvis_ai_provider_catalog
```
