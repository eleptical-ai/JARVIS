"""Tests for the local JARVIS self-improvement journal."""
import json
import tempfile
import unittest
from pathlib import Path

from jarvis_self_improvement import MAX_ENTRIES, build_review, record_feedback


class SelfImprovementTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "journal.json"

    def tearDown(self):
        self.temp.cleanup()

    def test_feedback_is_saved_locally_and_review_suggests_tests(self):
        result = record_feedback("Calculator answer was wrong", "accuracy", self.path)
        review = build_review(self.path)
        self.assertEqual(result["status"], "saved")
        self.assertEqual(review["total_feedback"], 1)
        self.assertEqual(review["category_counts"]["accuracy"], 1)
        self.assertIn("regression examples", review["suggestions"][0]["suggestion"])
        self.assertFalse(review["automatic_code_changes"])
        self.assertFalse(review["remote_upload"])

    def test_rejects_empty_long_or_unknown_category(self):
        for value, category in [("", "other"), ("x" * 2001, "other"), ("valid", "shell")]:
            with self.subTest(category=category):
                with self.assertRaises(ValueError):
                    record_feedback(value, category, self.path)

    def test_journal_is_bounded(self):
        for i in range(MAX_ENTRIES + 3):
            record_feedback(f"feedback {i}", "other", self.path)
        review = build_review(self.path)
        saved = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(review["total_feedback"], MAX_ENTRIES)
        self.assertEqual(saved["entries"][0]["feedback"], "feedback 3")


if __name__ == "__main__":
    unittest.main()
