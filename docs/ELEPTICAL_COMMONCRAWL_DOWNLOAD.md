# Bounded Common Crawl downloader

This tool can download a **small selected subset** of WET text files from the official Common Crawl archive. It defaults to one file and 500 MB total, checks server file size when available, enforces byte budgets while streaming, and saves a download manifest.

```bash
python eleptical_commoncrawl_download.py --crawl CC-MAIN-2026-43 --max-files 1 --max-total-bytes 500000000 --output-dir data/commoncrawl-download
python eleptical_commoncrawl_wet.py --input data/commoncrawl-download/<downloaded-file>.warc.wet.gz --output data/commoncrawl_retrieval.jsonl
python eleptical_knowledge_search.py index --input data/commoncrawl_retrieval.jsonl --db data/eleptical_knowledge.sqlite
```

Archive index and files are available from https://commoncrawl.org/get-started. This is not a full-archive downloader: the archive contains petabytes and is regularly updated. Do not commit downloaded archives or databases into Git. A crawl archive does not certify that each source grants model-training rights. Use output for retrieval/review until rights, privacy, quality, and safety have been assessed. Training requires a separately reviewed dataset and an actual training runtime.
