import json
import tempfile
import unittest
from pathlib import Path

from eleptical_github_knowledge import clean_text
from eleptical_knowledge_search import index_jsonl
from eleptical_model_router import retrieve_knowledge


class RouterKnowledgeTests(unittest.TestCase):
    def test_retrieves_indexed_source(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            corpus = root / "corpus.jsonl"
            database = root / "knowledge.sqlite"
            corpus.write_text(json.dumps({
                "repo": "owner/repo",
                "path": "README.md",
                "source_url": "https://github.com/owner/repo/blob/main/README.md",
                "license": "mit",
                "content": "Eleptical local retrieval can search documentation about model fine tuning and source attribution."
            }) + "\n", encoding="utf-8")
            index_jsonl(str(corpus), str(database))
            hits = retrieve_knowledge("documentation model fine tuning", db_path=str(database))
            self.assertTrue(hits)
            self.assertEqual(hits[0]["repo"], "owner/repo")
            self.assertIn("source_url", hits[0])

    def test_missing_index_is_safe(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(retrieve_knowledge("anything", db_path=str(Path(directory) / "missing.sqlite")), [])


if __name__ == "__main__":
    unittest.main()
