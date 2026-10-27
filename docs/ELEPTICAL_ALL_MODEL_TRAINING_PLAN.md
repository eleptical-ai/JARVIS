# Eleptical: All-Model Knowledge and Training Strategy

## Goal
Build a capable assistant by combining (1) model discovery, (2) permitted knowledge retrieval, (3) specialist model routing, and (4) measured fine-tuning of a suitable open-weight base model.

## Important boundary
There is no practical or lawful way to take the weights and private training data from every AI model in the world and train them all into one model. Proprietary systems such as hosted APIs do not expose their weights; open-weight model licenses vary; datasets have their own terms. Do not scrape private data, bypass access controls, or ingest model weights/datasets without checking their terms.

## Four complementary layers

1. **Catalog (metadata):** discover model IDs, task tags, sources, licenses, model cards, and update dates. This does not teach the language model facts or copy weights.
2. **Knowledge retrieval (RAG):** index public documentation, model cards, official technical papers, and user-approved documents with source URLs, timestamps, and license/provenance fields. Retrieve passages at answer time instead of baking changing facts into weights.
3. **Model routing:** run multiple installed, licensed models as specialist backends (coding, math, multilingual, vision/audio, summarization). Compare them on a fixed evaluation suite and route based on measured results, available hardware, latency, and privacy.
4. **Fine-tuning:** start from one permissively licensed, suitable base model; prepare a clean, deduplicated, quality-reviewed dataset with provenance; train a LoRA/QLoRA adapter; evaluate against a held-out set; keep the adapter only if it improves results without increasing unsafe or hallucinated answers.

## Staged execution plan

- [ ] Run the metadata catalog generator and preserve partial API errors.
- [ ] Add registry adapters only where the public API/terms allow it.
- [ ] Add a document ingestion pipeline with file-type limits, malware-safe handling, URL allowlists, attribution, license metadata, deduplication, and source deletion support.
- [ ] Build retrieval with citations and an index-refresh process.
- [ ] Add model-card/license review and runtime requirements to model selection.
- [ ] Expand the starter dataset beyond smoke-test scale; cover Hindi/Hinglish, English, coding, maths, reasoning, tool use, factuality, refusal/safety, and uncertainty.
- [ ] Split train/validation/test sets to avoid leakage; document each dataset's provenance and permitted use.
- [ ] Train a LoRA adapter on a suitable open model; save base model ID/revision, tokenizer revision, data manifest, training config, and adapter hash.
- [ ] Evaluate quality, hallucinations, prompt injection, privacy leakage, regression, latency, memory, and cost against a baseline.
- [ ] Publish only artifacts whose licenses permit redistribution; never publish secrets or private data.
- [ ] Enable model updates only after automated tests and explicit versioned approval.

## Completion criteria
The work is not complete merely because a catalog exists or a training script runs. Completion requires reproducible training, documented data provenance, evaluation results against a baseline, license review, security tests, model/version records, and a rollback path.

## Current status
The repository contains an initial bounded Hugging Face metadata discovery script, a curated source index, an Ollama local model router, a small 30-example smoke-test dataset, and a LoRA training scaffold/notebook. This is a foundation, not a trained or world-class Eleptical model. No trained adapter or benchmark success is claimed here.

## References
- Hugging Face PEFT documentation: https://huggingface.co/docs/peft
- Transformers PEFT guide: https://huggingface.co/docs/transformers/peft
- Hugging Face model hub: https://huggingface.co/models
