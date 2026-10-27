# Public Internet Data for Eleptical: Safe Collection Strategy

There is no practical one-click way to download and train on the entire Internet. Common Crawl archives petabytes of web data and billions of pages; even though access to the archive is free, storage, filtering, compute, and training are not free. See the official [Common Crawl overview](https://commoncrawl.org/overview) and [get-started guide](https://commoncrawl.org/get-started).

## What this collector does

`eleptical_public_web_collector.py` is a bounded, same-host crawler for explicitly supplied public seed URLs. It checks robots.txt (fails closed if it cannot fetch the policy), uses a descriptive user agent, rate-limits requests, limits page count and bytes, skips common account/search routes, removes scripts/styles, deduplicates text, and records source URLs.

Example:

```bash
python eleptical_public_web_collector.py \
  --seed https://docs.python.org/3/ \
  --max-pages 20 --delay 2 \
  --output data/eleptical_public_web.jsonl
```

Only crawl sites you have permission to access and follow their terms. Robots.txt is not a license. The output intentionally labels each page's license as `unknown` and its purpose as retrieval-only pending rights review. Do not use it for model training until rights, privacy, factuality, and content safety have been reviewed.

## Recommended path to better Eleptical

1. Use curated, documented datasets with compatible licenses. Hugging Face dataset cards and metadata expose information such as license and task; inspect the dataset itself before using it: https://huggingface.co/docs/hub/datasets-overview
2. Use web retrieval for current knowledge rather than embedding every page into weights.
3. Deduplicate, language-identify, remove personal/sensitive and unsafe content, and preserve source provenance.
4. Build human-reviewed instruction examples; raw web text is not automatically a useful prompt/response training example.
5. Split train/evaluation data before training; train a LoRA adapter on an actual GPU; compare benchmark scores against the base model.
6. Keep the dataset and model artifacts out of Git unless the size and licenses permit it.

This repository's code can prepare a bounded pipeline. It does not mean a crawl or training run has been executed. A trained adapter only exists after a successful GPU training run and saved artifacts.
