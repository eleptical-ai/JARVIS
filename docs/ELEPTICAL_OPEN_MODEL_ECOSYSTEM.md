# Eleptical open-model ecosystem and routing plan

## Important distinction

There are far too many open and open-weight models to literally combine every model's parameters into one model. Architectures, tokenizers, training recipes, licenses, and hardware requirements differ. Combining weights directly is not generally valid. Eleptical therefore uses a **model-router / specialist ensemble**: keep compatible models separate, choose a suitable specialist, fall back to another installed model, and evaluate outputs. This adds access to capabilities without claiming the models' weights have been merged.

"Open source" and "open weights" are not identical. Before downloading, fine-tuning, redistributing, or using a model commercially, review its exact license, model card, safety restrictions, and dataset provenance.

## Model families to evaluate (not a claim that every model is installed)

- General chat and multilingual: Qwen, Llama, Gemma, Mistral, OLMo, Phi, Granite, Aya.
- Coding: Qwen Coder, DeepSeek Coder, StarCoder, CodeGemma, Devstral.
- Reasoning and mathematics: DeepSeek reasoning models, Qwen reasoning variants, Phi reasoning variants, math-specialized models.
- Vision and documents: Qwen-VL, LLaVA, Pixtral, Gemma multimodal variants, and other licensed vision-language models.
- Embeddings and retrieval: E5, BGE, GTE, Nomic Embed, and compatible embedding models.
- Speech and audio: Whisper-family transcription models, Piper/other TTS engines, and speech models with compatible licenses.
- Safety and moderation: Granite Guardian and other evaluated classifiers/guard models.
- Image generation: compatible diffusion-family models such as Stable Diffusion variants, handled as a separate image-generation service rather than a chat model.
- Specialized tasks: rerankers, OCR, translation, structured-output/decision models, and domain-specific models.

This is a starter shortlist for research, not an exhaustive worldwide inventory or endorsement. Check the current upstream model cards and licenses.

## Current implementation

The file eleptical_model_router.py currently routes text requests among locally installed Ollama models for general chat, coding, maths, multilingual tasks, and summarization. It checks installed models, tries candidates in order, and falls back when a model fails. It does not download models automatically, call remote APIs, or merge model weights. Its keyword task detection is a simple baseline; it needs benchmark-driven improvement.

The small candidate list in the router is illustrative. Models must be explicitly pulled into Ollama and their exact model names must match the router configuration. Large models may not fit an 8 GB RAM / integrated-graphics computer.

## Suggested phased roadmap

1. Registry: maintain a versioned catalog of model ID, task strengths, language/vision/audio support, license URL, quantization, hardware needs, and provenance.
2. Adapters: define common interfaces for chat, tools, embeddings, reranking, vision, speech, and image generation. Do not assume all models share an API.
3. Routing: select specialists using task classification, installed/available capabilities, latency, context size, cost, and privacy settings.
4. Fallback: retry another eligible provider on transient errors; don't loop indefinitely. Never silently send local-only user data to cloud providers.
5. Evaluation: run the same held-out tests for correctness, coding, math, multilingual quality, tool-use reliability, latency, cost, privacy, and safety. Track results by model/version.
6. Ensembling: use multiple models only where measurable gains justify latency and compute; optionally ask a separate verifier to critique high-impact outputs.
7. Multimodal services: add vision, OCR, speech, and image-generation adapters separately.
8. Fine-tuning: fine-tune only with a sufficiently large, clean, licensed dataset and a suitable GPU. Keep a held-out set and compare against the base model.
9. Release: publish model cards, licenses, limitations, reproducible evaluations, and artifact hashes.

## Local setup example

Install Ollama from its official site, then pull only models that fit your device and whose license you have reviewed. Examples of small candidates (availability and names may change):

    ollama pull qwen2.5:3b
    ollama pull qwen2.5-coder:3b
    ollama pull llama3.2:3b

Then run the router's tests:

    python -m unittest -v test_eleptical_model_router.py

A router call requires the Ollama service running locally. The router only accesses loopback addresses and never silently uses a cloud endpoint.

## Hardware and cost reality

Small quantized models may run on an 8 GB RAM computer, but only one or a few at a time and performance varies. Large models often require substantial GPU memory or hosted compute. Free cloud GPU availability, session duration, and quotas are not guaranteed. This repository does not automatically provision a paid cloud GPU.
