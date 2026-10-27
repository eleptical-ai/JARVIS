# Bounded Whole-GitHub Discovery

GitHub is far too large for a single practical training run. This workflow uses topic-based repository search to sample candidate public repositories, then collects documentation only from repositories whose GitHub metadata reports a recognized permissive license. It is not an exhaustive GitHub crawl and it does not train model weights.

## Run from GitHub Actions

Open **Actions → Eleptical GitHub Knowledge Collection → Run workflow**. Select topics and a bounded maximum repository count. The workflow produces an artifact containing:
- discovered repository metadata,
- a JSONL corpus of selected README/docs text,
- a provenance manifest.

The default is 30 repositories for a bounded initial run. Increase gradually after reviewing storage, quality, rate limits, licenses, and corpus contents.

## Why this is not "all GitHub"

GitHub Search has query/result limits and API rate limits; topic searches only cover selected queries. Public repositories may have no license or custom terms. Search metadata cannot certify that every file is safe or reusable. The collector skips unknown/non-allowlisted licenses by default, but human review is still required.

## This workflow does not train the model

The GitHub-hosted runner is used for bounded data collection only. It does not provision a GPU, run LoRA training, or change Eleptical's model weights. The resulting artifact must be reviewed, deduplicated, transformed into suitable training examples or indexed for retrieval, then trained and benchmarked on a suitable machine. Raw documentation is usually better used in a retrieval index than fed directly as instruction-tuning examples.

See GitHub API limits: https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api
