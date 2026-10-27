# GitHub Knowledge Ingestion for Eleptical

This pipeline collects documentation from **explicitly selected public GitHub repositories** into a local JSONL corpus with a provenance manifest. It does not crawl all GitHub, download model weights, or run model training.

## Run

```bash
python eleptical_github_knowledge.py --repos huggingface/datasets huggingface/peft --output data/github_knowledge_corpus.jsonl --manifest data/github_knowledge_manifest.json
```

Repositories without a recognized permissive SPDX license are skipped by default. Verify each repository's license and intended use before considering `--allow-unknown-license`. Public visibility alone does not grant reuse rights.

The script only selects README and documentation text files (`.md`, `.mdx`, `.rst`, `.txt`) from root/docs/doc/.github, caps file and total sizes, records source URLs/revision/license, and redacts common token-like strings. Redaction is not a guarantee that all secrets or personal data are removed.

## How this becomes useful

- **Knowledge retrieval (recommended first):** chunk the corpus, index it, retrieve relevant passages at question time, and cite source URLs.
- **Fine-tuning (later):** after human review, create question/answer examples from permitted documents, preserve attribution and dataset provenance, remove duplicates, and hold out an evaluation split. Raw documentation alone is not automatically a good instruction-tuning dataset.
- **No training has been run by this collector.** Run a real training workflow separately on a suitable GPU and evaluate before claiming an improvement.

The Hugging Face Datasets library supports local JSON/JSONL and repository-hosted datasets; see its loading documentation: https://huggingface.co/docs/datasets/loading.
