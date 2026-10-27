# Common Crawl WET processing

Common Crawl publishes large web archives and plaintext WET extracts. Archives are petabyte-scale, so this project processes **only WET files already obtained by the operator**, with explicit record limits.

Official sources:
- https://commoncrawl.org/overview
- https://commoncrawl.org/get-started
- https://www.commoncrawl.org/terms-of-use

Example after obtaining a WET file from an official Common Crawl archive:

```bash
python eleptical_commoncrawl_wet.py --input /path/to/file.warc.wet.gz --max-records 1000 --output data/commoncrawl_retrieval.jsonl
python eleptical_knowledge_search.py index --input data/commoncrawl_retrieval.jsonl --db data/eleptical_knowledge.sqlite
```

Repeat `--input` for more files. Use `--allow-host docs.python.org` (repeatable) to restrict pages to specific hosts.

The output sets `license_status=unverified` and `purpose=retrieval_only_pending_rights_review`. Common Crawl provides an archive, not a blanket assertion that every source is licensed for model training. Review the applicable terms, original content rights, privacy, quality, language, safety, and attribution before training. Do not treat this as a full Common Crawl download or as a training run. Keep large datasets and generated databases out of Git.
