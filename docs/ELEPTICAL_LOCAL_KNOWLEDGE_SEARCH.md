# Local Knowledge Search

After a GitHub collection workflow has produced `data/github_knowledge_corpus.jsonl`, create a local searchable index:

```bash
python eleptical_knowledge_search.py index --input data/github_knowledge_corpus.jsonl --db data/eleptical_knowledge.sqlite
python eleptical_knowledge_search.py search --query "LoRA fine tuning" --db data/eleptical_knowledge.sqlite --limit 5
```

This uses SQLite FTS5, keeps source URL/license metadata with each chunk, and runs locally. The first command indexes reviewed corpus text; the second returns matching chunks and provenance. Review results for accuracy and relevance before using them in an answer or training dataset.

This is retrieval, not fine-tuning. It does not alter model weights. Avoid committing large corpus databases or any sensitive source material to the repository.
