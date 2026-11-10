# Eleptical Multi-Teacher Learning

## Goal
Give Eleptical a provider-neutral way to consult multiple AI teachers, compare
their answers, expose disagreement, and prepare carefully reviewed examples for
a later supervised fine-tuning/distillation run.

## What this does
- Accepts explicitly configured teacher callables (local or remote adapters).
- Isolates individual provider failures.
- Keeps separate teacher answers and reports disagreement instead of pretending
  that majority agreement proves truth.
- Rejects likely secrets.
- Exports a distillation row only when provenance, an allow-listed license,
  safety review, and explicit user approval are all present.

## What this does not do
- It does not connect to every AI company automatically.
- It does not obtain proprietary model weights, private datasets, or hidden
  chain-of-thought.
- It does not train model weights or create AGI/SGI by itself.
- It does not enable paid APIs or upload user data.
- The answer-length score is only a routing heuristic, not a quality or
  factuality measurement.

## Integration path
1. Add adapters only for providers the user has authorized and whose terms allow
   the intended use. Prefer local/open-weight models and free tiers.
2. Add a task-specific benchmark and independent factual checks.
3. Review and license-check candidate examples; never auto-train on raw model
   output.
4. Export approved JSONL through the existing Eleptical dataset audit pipeline.
5. Run LoRA only on an authorized GPU; compare against a held-out baseline and
   retain the previous adapter for rollback.

## Privacy and cost defaults
No provider is enabled by this module until an adapter is explicitly supplied.
No keys are stored here. Keep credentials in the runtime secret manager, never
in source code or prompts. Use local/free resources first; do not provision paid
compute without explicit approval.
