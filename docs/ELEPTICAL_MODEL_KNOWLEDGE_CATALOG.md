# Eleptical Open-Model Knowledge Catalog

## Purpose

Eleptical should know **which public models exist, what they are designed for,
where their model cards and weights live, and what restrictions apply**. This
catalog is a first step toward model discovery and selection; it is not a dump
of model training data or model weights.

## What can be catalogued

- Model identifiers, task/pipeline tags, libraries, update dates, download and like counts.
- Public tags and license metadata where the source exposes them.
- Links can be derived from the source identifier (for example, a Hugging Face model ID).
- Additional registries can be added through separate adapters, such as Ollama's library,
  GitHub model projects, and official model-provider catalogues.

## What is not automatically copied

- Model weights (often gigabytes, sometimes gated or licensed separately).
- Private training data, proprietary model internals, or another model's hidden parameters.
- Full model-card text or third-party datasets without checking their terms.
- API credentials, gated weights, or private repositories.

Public metadata does not guarantee that a model is open-source, safe, accurate, free,
or suitable for commercial use. Eleptical must preserve the source and license fields
and require a human review before using gated or restricted assets.

## Generate a metadata catalog

A small curated source index is also stored at `data/eleptical_model_sources.json`. It points to major model-family pages and official proprietary-provider documentation. It is intentionally a discovery seed, not an exhaustive model list. Include it in generated output with `--include-seed`.

Run this only when internet access is available:

```bash
python eleptical_model_catalog.py --limit-per-task 100 --include-seed --output data/eleptical_model_catalog.json
```

To make a smaller test catalog:

```bash
python eleptical_model_catalog.py --tasks text-generation summarization --limit-per-task 10
```

The script uses the public Hugging Face Hub API, fetches bounded task-specific
metadata, deduplicates model IDs, records partial API failures, and **does not
download weights or run the models**. Review the saved `errors` field and the
source model cards before relying on results. API results can change over time.

## How Eleptical should use the catalog

1. Filter candidates by task and runtime constraints (RAM, CPU/GPU, context length).
2. Check license, safety notes, supported languages, and model-card limitations.
3. Prefer models with evaluation evidence relevant to the user's task.
4. Test candidates locally or through explicitly configured APIs.
5. Route tasks to available models; fall back only to models that are installed and healthy.
6. Record benchmark results separately from catalogue metadata.
7. Never claim a model is installed, trained, tested, or superior merely because it is listed.

## Hardware and cost reality

A catalogue is small metadata; model weights are a separate matter. On a machine with
8 GB RAM and integrated graphics, many large models will not run comfortably. Use small,
quantized models locally and treat cloud inference/GPU access as optional, subject to
provider limits and costs. No script can guarantee that all cloud services or GPU tiers
remain free.

## Future adapters

- Ollama model-library metadata and installed local models.
- Additional public model registries and research repositories.
- Vision, audio, embedding, reranking, OCR, and agent/tool models.
- License normalization and duplicate/fork detection.
- Reproducible benchmark records with hardware and quantization details.
