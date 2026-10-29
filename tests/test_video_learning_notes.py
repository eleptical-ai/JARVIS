import json
import tempfile
import unittest
from pathlib import Path

from eleptical_knowledge_search import index_jsonl, search


class VideoLearningNotesTests(unittest.TestCase):
    def test_neural_network_note_is_retrievable_and_not_training_data(self):
        source = Path(__file__).resolve().parents[1] / "data" / "learning" / "neural_networks_intro.jsonl"
        row = json.loads(source.read_text(encoding="utf-8").strip())
        self.assertEqual(row["source_url"], "https://www.youtube.com/watch?v=aircAruvnKk")
        self.assertTrue(row["retrieval_only"])
        self.assertFalse(row["training_eligible"])
        self.assertIn("weights and biases", row["content"])
        with tempfile.TemporaryDirectory() as temp:
            db = str(Path(temp) / "knowledge.sqlite")
            self.assertEqual(index_jsonl(str(source), db), 1)
            hits = search(db, "weights biases", 3)
            self.assertTrue(hits)
            self.assertEqual(hits[0]["source_url"], row["source_url"])


if __name__ == "__main__":
    unittest.main()
