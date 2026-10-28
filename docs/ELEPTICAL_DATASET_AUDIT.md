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

## Resource and overwrite limits

The auditor currently caps the source file at 50 MiB, each JSONL line at 80,000 bytes, and unique reviewed examples at 50,000. It reads oversized lines in bounded chunks, reports at most 20 invalid-row diagnostics, caps provenance/license lengths, and includes at most 1,000 unique provenance/license pairs in the report. The report states whether that summary was truncated. Output paths are checked so `train.jsonl`, `eval.jsonl`, or `audit-report.json` cannot overwrite the source file. These limits reduce accidental or hostile resource exhaustion; they do not replace human review or establish dataset license compatibility. The Eleptical GitHub Actions pull-request path filter includes this audit test so changes to the bounds are exercised in CI.

The audit report is not legal advice or proof that a license allows model training. A human must review data quality, source terms, privacy, factuality, safety, attribution, and contamination between train/eval sets. This tool does not scrape GitHub, generate answers, or train model weights. The 30-example starter file is too small for meaningful quality claims.
