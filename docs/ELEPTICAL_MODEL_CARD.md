# Eleptical — JARVIS's personal AI model

**Model name:** Eleptical  
**Assistant product:** JARVIS  
**Current implementation:** Local inference adapter using Ollama and a selected open-weight base model.  
**Training status:** Fine-tuning workflow scaffold added; no actual training run or trained weights have been produced yet.

## Vision
Eleptical is intended to become the personal model powering JARVIS. Its development plan is to establish a local inference baseline, build a carefully reviewed dataset, optionally fine-tune an eligible base model, and evaluate improvements before deploying.

## Current limitations
- The current adapter supplies a persona and optional bounded context; it is not a foundation model trained from scratch.
- Fine-tuning requires suitable hardware and dependencies, reviewed training data, and evaluation.
- Do not claim the model is trained or production-ready until a real training run completes and is evaluated.
- Keep private conversations and credentials out of training data unless specifically reviewed and consented to.
