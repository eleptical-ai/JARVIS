# JARVIS Cloud Workstation (free-first)

This is an optional browser-based development and experiment environment for the existing JARVIS repository. It does **not** replace the Render gateway, change the `main` branch, or provision a permanent virtual desktop.

## Selected operating model

- **Browser workspace:** Google Colab notebook, opened by the user while signed into their own Google account.
- **GPU:** opportunistic Colab free GPU only when Google offers it. CPU mode remains available for repository inspection and lightweight tests.
- **Persistent source of truth:** GitHub repository `vivekshende812/JARVIS`, branch `main`.
- **Persistent experiment output:** download artifacts from the notebook or explicitly mount the user's Google Drive. Colab runtime disks are temporary.
- **Production API:** keep the existing Render `jarvis-cloud` service separate. Do not install Ollama on Render and assume it can reach a PC; loopback addresses refer to the same machine/container.

## Start the browser workstation

1. Open [JARVIS Cloud Workstation notebook](https://colab.research.google.com/github/vivekshende812/JARVIS/blob/feature/jarvis-cloud-workstation/notebooks/JARVIS_Cloud_Workstation.ipynb).
2. Sign in to Google and choose **Connect**.
3. For GPU experiments only, choose **Runtime → Change runtime type → T4 GPU** (or another GPU if Google offers one). If GPU is unavailable, use CPU for the non-training cells; do not repeatedly reconnect to chase a GPU.
4. Run the cells in order. The notebook clones the public repository's `main` branch into the temporary runtime and performs read-only inspection plus compile/test checks.
5. Use the separate [Eleptical LoRA training notebook](https://colab.research.google.com/github/vivekshende812/JARVIS/blob/main/notebooks/Eleptical_LoRA_Training.ipynb) only after reviewing the dataset, model license, and training plan.

## Zero-accidental-billing guardrails

- Stay on Colab's free-of-charge tier. Do not subscribe to Colab Pro, Pay As You Go, Google Cloud, or enable paid compute for this setup.
- Do not add a payment method or create a Google Cloud VM/project for this workflow.
- The notebook contains no paid API calls, no cloud GPU rental, no billing setup, and no public tunnel.
- Do not paste API keys, Render bearer tokens, passwords, or private chat logs into notebook cells.
- Do not expose a notebook runtime or JARVIS API server to the public internet with ngrok, Cloudflare Tunnel, or similar services.
- Stop/disconnect the runtime when finished. Free Colab limits and GPU availability are dynamic; sessions can terminate and local runtime files disappear.
- GPU availability is not guaranteed. A CPU runtime is a fallback for code review and lightweight tests, not for LoRA fine-tuning.

## What this is and is not

This is a browser-accessible notebook workstation, not a full Windows/Linux graphical desktop and not a 24/7 server. Colab is interactive and temporary. A persistent browser IDE or full remote desktop would be a separate service and must be assessed for free eligibility and billing protections before use.

## Existing JARVIS components preserved

The workflow uses the existing `main` branch and does not overwrite source files. JARVIS's Render deployment, web UI, Android client, Windows client, Ollama adapter, model router, and existing Eleptical training notebook remain separate and unchanged.

## Training release gate

Do not claim Eleptical has been trained or improved merely because a notebook ran. Keep the base model, adapter artifact, dataset provenance, held-out evaluation results, and training report. Compare base vs adapter on the same held-out evaluation set before considering deployment. See [Eleptical training plan](ELEPTICAL_TRAINING_PLAN.md).
