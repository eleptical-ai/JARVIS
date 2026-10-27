import json
import tempfile
import unittest
from pathlib import Path
from jarvis_prepare_training_data import convert

class TrainingDataTests(unittest.TestCase):
    def test_converts_valid_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, dest = Path(tmp)/"in.jsonl", Path(tmp)/"out.jsonl"
            source.write_text(json.dumps({"prompt":"Hi","response":"Hello"})+"\n", encoding="utf-8")
            self.assertEqual(convert(source, dest), 1)
            item = json.loads(dest.read_text(encoding="utf-8"))
            self.assertEqual(item["messages"][0]["content"], "Hi")
            self.assertEqual(item["messages"][1]["content"], "Hello")

    def test_rejects_missing_response(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, dest = Path(tmp)/"in.jsonl", Path(tmp)/"out.jsonl"
            source.write_text(json.dumps({"prompt":"Hi"})+"\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                convert(source, dest)

    def test_rejects_empty_dataset(self):
        with tempfile.TemporaryDirectory() as tmp:
            source, dest = Path(tmp)/"in.jsonl", Path(tmp)/"out.jsonl"
            source.write_text("\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                convert(source, dest)

if __name__ == "__main__":
    unittest.main()
