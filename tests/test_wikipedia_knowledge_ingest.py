import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import wikipedia_knowledge_ingest as wiki


class WikipediaKnowledgeIngestTests(unittest.TestCase):
    def test_search_clamps_result_count_and_encodes_topic(self):
        with patch.object(wiki, "request_json", return_value={"pages": [{"title": "Artificial intelligence"}, {"title": "Machine learning"}]}) as request:
            titles = wiki.search_titles("AI & learning", "en", 100)
        self.assertEqual(titles, ["Artificial intelligence", "Machine learning"])
        self.assertIn("limit=10", request.call_args.args[0])
        self.assertIn("AI+%26+learning", request.call_args.args[0])

    def test_fetch_summary_returns_attributed_retrieval_only_record(self):
        responses = [
            {"title": "Artificial intelligence", "description": "Machine intelligence"},
            {"title": "Artificial intelligence", "html_url": "https://en.wikipedia.org/wiki/Artificial_intelligence",
             "source": "Artificial intelligence is a field of science. It studies [[intelligent agents|agents]]."},
        ]
        with patch.object(wiki, "request_json", side_effect=responses):
            row = wiki.fetch_summary("Artificial intelligence", "en")
        self.assertEqual(row["source_url"], "https://en.wikipedia.org/wiki/Artificial_intelligence")
        self.assertIn("CC BY-SA", row["license"])
        self.assertTrue(row["retrieval_only"])
        self.assertFalse(row["training_eligible"])
        self.assertIn("intelligent agents", row["content"])

    def test_ingest_writes_jsonl_records(self):
        row = {"repo": "wikipedia", "path": "en/AI", "source_url": "https://en.wikipedia.org/wiki/AI",
               "license": wiki.LICENSE, "content": "AI knowledge", "retrieval_only": True,
               "training_eligible": False}
        with tempfile.TemporaryDirectory() as temp:
            output = str(Path(temp) / "wiki.jsonl")
            with patch.object(wiki, "search_titles", return_value=["AI"]), patch.object(wiki, "fetch_summary", return_value=row), patch.object(wiki.time, "sleep"):
                count = wiki.ingest(["AI"], output, per_topic=2, delay=0)
            self.assertEqual(count, 1)
            self.assertEqual(json.loads(Path(output).read_text(encoding="utf-8")), row)

    def test_rejects_invalid_language(self):
        with self.assertRaises(ValueError):
            wiki.search_titles("science", "en/../../", 3)


if __name__ == "__main__":
    unittest.main()
