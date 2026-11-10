# Eleptical Multi-Teacher Learning

## Goal
Give Eleptical a provider-neutral way to consult a bounded set of explicitly
configured AI teachers, compare their answers, expose disagreement, and prepare
carefully reviewed examples for a later supervised fine-tuning/distillation run.

## What this implementation does
- Accepts explicitly configured teacher callables (local or remote adapters).
- Limits a council to five teachers by default and bounds prompt/answer lengths.
- Isolates individual provider failures and discards empty or secret-bearing
  responses.
- Reports exact normalized-text agreement as a descriptive fraction. It does
  not rank teachers by answer length, assign a quality score, or treat agreement
  as evidence that a factual claim is true.
- Rejects training rows containing detected secrets, email addresses or phone
  numbers.
- Exports a distillation row only when provenance, an allow-listed SPDX license,
  explicit permission for training/distillation, safety review, and explicit
  user approval are all present.

## Important limitations
- The council is orchestration code, not a connected provider service. No
  provider is activated until an authorized adapter and credentials are
  configured in an approved secret manager.
- The PII checks are conservative pattern filters, not a complete privacy
  classifier. Human review remains mandatory.
- An SPDX license identifier alone does not prove that a particular source or
  dataset grants training rights. The training_permission flag must be backed
  by the source's actual terms or explicit rights-holder permission.
- The allow-list is a preliminary gate, not legal advice or a substitute for
  checking source-specific terms, attribution, share-alike and database rights.
- No proprietary model weights, private datasets, hidden chain-of-thought, or
  user files are obtained.
- This change does not train model weights or create AGI/SGI.

## Integration path
1. Add adapters only for providers the user has authorized and whose current
   terms allow the intended inference and training/distillation use. Prefer
   local/open-weight models and genuinely free tiers.
2. Independently verify factual claims against trusted sources; teacher
   agreement is not a factuality metric.
3. Review candidate examples for source rights, provenance, safety and privacy.
   Never auto-train on raw model output.
4. Obtain explicit user approval and export approved JSONL through the existing
   Eleptical dataset audit pipeline.
5. Run LoRA only on an authorized free GPU; compare against a held-out baseline
   and retain the previous adapter for rollback.

## Privacy and cost defaults
No provider is enabled by this module until an adapter is explicitly supplied.
No keys are stored here. Keep credentials in the runtime secret manager, never
in source code or prompts. Use local/free resources first; do not provision paid
compute without explicit approval.
