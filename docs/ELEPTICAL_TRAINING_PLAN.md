# Eleptical: practical training plan

## Honest current status

Eleptical currently consists of a local Ollama adapter around an existing open-weight model, training-data preparation, and an optional LoRA training script. No trained Eleptical weights have been produced in this repository session. Code being committed is not the same as training a model.

## Staged plan

1. **Run a baseline locally.** Install Ollama, pull a suitable small model, run the adapter, and save benchmark output before changing weights.
2. **Build a reviewed dataset.** Use examples we have permission to use. Include reasoning, coding, Hindi/Hinglish, instruction following, tool-use patterns, and safe refusal/uncertainty cases. Exclude secrets and personal/private chats. Keep a held-out evaluation set separate from training.
3. **Validate and deduplicate.** Check malformed records, duplicate examples, answer quality, language balance, privacy, and licensing. More data is not automatically better.
4. **Fine-tune a compatible base.** Use LoRA/QLoRA only after checking model license, architecture compatibility, dependency versions, GPU VRAM, and storage. Keep the original base model for rollback.
5. **Evaluate before release.** Compare base vs adapter on the same held-out set and the local smoke benchmark; inspect correctness, hallucinations, coding behavior, safety, and latency. Do not rely on keyword checks alone.
6. **Deploy gradually.** Keep a rollback path, model/version metadata, resource limits, and explicit consent for any cloud model routing.

## Local smoke benchmark

With Ollama running and the model pulled:

```sh
python -m unittest -v test_eleptical_benchmark.py test_eleptical_training.py test_jarvis_personal_model.py test_jarvis_prepare_training_data.py\npython eleptical_benchmark.py --model qwen2.5:3b
```

It writes `eleptical-benchmark-results.json`. Run the unit tests before using the training script. The benchmark runs locally and does not call cloud APIs. Its small set of keyword checks is only a smoke test, not a reliable measure of intelligence or proof of superiority.

## Hardware and cost

An 8 GB RAM PC with Intel integrated graphics can be useful for quantized 1B–3B local inference, depending on available memory and speed. It is not a practical machine for reliably fine-tuning a modern language model. Training may need a compatible GPU host and can cost money; no paid job should be started without reviewing the cost first.

## Release gate

Do not describe Eleptical as trained, production-ready, or better than all other models until a real training run finishes, the weights/adapters are saved, held-out evaluations are reviewed, and reproducible comparisons support the claim.


## Cloud GPU option (Colab)

The repository includes [notebooks/Eleptical_LoRA_Training.ipynb](../notebooks/Eleptical_LoRA_Training.ipynb), a user-started notebook for GPU fine-tuning with a reviewed JSONL dataset. Open the notebook in Google Colab, select a GPU runtime, upload your dataset when prompted, and run cells in order. Free GPU access and quotas are controlled by Colab and may be unavailable. This assistant cannot start a Colab runtime or access your Google Drive from GitHub. The notebook saves an adapter and evaluation report; it does not merge those weights into the base model or deploy them automatically.
