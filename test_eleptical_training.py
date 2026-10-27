import json
import tempfile
import unittest
from pathlib import Path
from train_jarvis_lora import load_records

class FakeTokenizer:
    def apply_chat_template(self, messages, tokenize, add_generation_prompt):
        self.assertions = (tokenize, add_generation_prompt)
        # Represent each message as one token; full sequence adds the assistant token.
        result = []
        for message in messages:
            if message["role"] == "user":
                result.extend([10, 11])
            else:
                result.extend([30, 20, 21])
        if add_generation_prompt:
            result.extend([30])
        return result

class TrainingLabelTests(unittest.TestCase):
    def test_masks_prompt_and_keeps_assistant_targets(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "data.jsonl"
            source.write_text(json.dumps({"messages":[
                {"role":"user","content":"hi"},
                {"role":"assistant","content":"hello"}
            ]}) + "\n", encoding="utf-8")
            rows = load_records(source, FakeTokenizer(), 64)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["input_ids"], [10, 11, 30, 20, 21])
        self.assertEqual(rows[0]["labels"], [-100, -100, -100, 20, 21])

    def test_requires_assistant_last(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "data.jsonl"
            source.write_text(json.dumps({"messages":[{"role":"user","content":"hi"}]}) + "\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_records(source, FakeTokenizer(), 64)

    def test_rejects_invalid_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "data.jsonl"
            source.write_text("{not json}\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_records(source, FakeTokenizer(), 64)

if __name__ == "__main__":
    unittest.main()
