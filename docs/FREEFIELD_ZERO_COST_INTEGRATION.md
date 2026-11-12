# Freefield integration (zero-cost / no GPU wake)

JARVIS can inspect a separately hosted Freefield instance through a small read-only adapter.
This integration is deliberately **not** a GPU deployment and does not start any cloud compute.

## What is included

- `jarvis_freefield.py`: authenticated HTTPS client with bounded responses/timeouts, redirect rejection, and loopback-only HTTP support.
- `freefield_catalog` JARVIS tool: reads `GET /api/apps` and returns the Freefield app catalog (including ready/draft metadata and model/VRAM descriptions).
- `freefield_status` JARVIS tool: reads the passive `GET /api/gpu` endpoint. It does not call `POST /api/gpu/wake`.
- The adapter never calls `POST /api/apps/:id/run`, `POST /api/gpu/wake`, model download endpoints, or Modal APIs.

The upstream Freefield repository currently describes 120 apps (119 ready and one draft). Listing those apps in JARVIS does not mean their workflows have been run or that the corresponding model weights are hosted.

## Configure only when a Freefield server already exists

Set these server-side environment variables on the JARVIS host:

- `JARVIS_FREEFIELD_BASE_URL`: the HTTPS origin of an already-running Freefield server, e.g. `https://your-freefield-host.example`.
- `JARVIS_FREEFIELD_TOKEN`: its `FREEFIELD_TOKEN`. Store this as a secret; never commit it or expose it to browser code.

For local development only, `http://127.0.0.1:8000` is accepted. Remote HTTP is rejected.
If either variable is absent, the tools fail closed with a configuration message.

## ₹0 operating policy

A ₹0 budget means:
1. Do not deploy Modal GPU apps or create paid resources.
2. Do not wake a GPU, download model weights, start a training job, or submit a Freefield workflow.
3. Use only a Freefield server that the user already has running under a genuinely free allowance, or run catalog/UI-only development locally.
4. Check the provider's current pricing, free quotas, and billing safeguards before connecting any hosted service. A free-tier label is not a guarantee of zero charges.
5. Do not configure automatic paid fallback. If no free compute is available, keep generation disabled and show the limitation.

Freefield's Modal architecture scales GPU work down after inactivity, but a workflow run still consumes cloud GPU compute. This JARVIS adapter intentionally avoids that path.

## Current limits

This PR adds catalog/status discovery only. It does not yet embed Freefield's full web frontend, proxy image/video uploads, run generation workflows, or provide a hosted ComfyUI backend. Actual creative generation needs a reachable Freefield/ComfyUI host with GPU resources; the user's Intel integrated graphics and 16 GB RAM should not be assumed to run the large upstream model catalog.

## Tests

Run:

```bash
python -m unittest -v test_jarvis_freefield test_jarvis_tool_registry
```
