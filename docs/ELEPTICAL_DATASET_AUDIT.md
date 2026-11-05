# Eleptical reviewed dataset audit

Before fine-tuning, prepare a JSONL file with one reviewed item per line:

```json
{"prompt":"Explain HTTPS simply.","response":"HTTPS encrypts data between a browser and a website; it does not guarantee that the site is trustworthy.","provenance":"author-created example v1","license":"CC0-1.0"}
```

Run:

```bash
python eleptical_dataset_audit.py data/eleptical-reviewed-source.jsonl --output-dir data/eleptical-audited
```

Outputs are `train.jsonl`, `eval.jsonl`, and `audit-report.json`. The script removes exact prompt/response duplicates, requires provenance and a license field, and makes a deterministic holdout split. It refuses invalid rows rather than silently dropping them.

The audit report is not legal advice or proof that a license allows model training. A human must review data quality, source terms, privacy, factuality, safety, attribution, and contamination between train/eval sets. This tool does not scrape GitHub, generate answers, or train model weights. The 30-example starter file is too small for meaningful quality claims.

## Resource and overwrite limits

The auditor caps the source file at 50 MiB, each JSONL line at 80,000 bytes, and unique reviewed examples at 50,000. Oversized lines are drained in bounded chunks; at most 20 invalid-row diagnostics are retained. Provenance and license values are length-limited, and the report includes at most 1,000 unique provenance/license pairs with an explicit truncation flag. Invalid UTF-8 is rejected. The resolved output paths are checked so `train.jsonl`, `eval.jsonl`, or `audit-report.json` cannot overwrite the source dataset. These controls reduce accidental or hostile resource exhaustion; they do not establish that a license permits model training.


## Duplicate provenance and license handling

Exact prompt/response duplicates with the same license identifier are still deduplicated in the training split, but every validated source/license pair is retained in the bounded audit report, including duplicate rows from additional sources. If the same prompt/response pair appears with a different license identifier, the audit rejects the dataset rather than silently choosing one license. The report distinguishes validated source rows from unique training examples. This is an audit safeguard, not a legal determination that any license permits fine-tuning.
