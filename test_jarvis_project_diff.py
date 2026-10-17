"""Tests for the read-only project comparison tool."""
import tempfile
import unittest
from pathlib import Path
from jarvis_project_diff import snapshot, compare_snapshots


class ProjectDiffTests(unittest.TestCase):
    def test_added_changed_removed_and_ignored_directories(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            old, new = base / "old", base / "new"
            old.mkdir(); new.mkdir()
            (old / "same.txt").write_text("old", encoding="utf-8")
            (old / "gone.txt").write_text("gone", encoding="utf-8")
            (new / "same.txt").write_text("new", encoding="utf-8")
            (new / "added.txt").write_text("added", encoding="utf-8")
            (new / "node_modules").mkdir()
            (new / "node_modules" / "ignored.js").write_text("ignored", encoding="utf-8")
            result = compare_snapshots(snapshot(old), snapshot(new))
        self.assertEqual(result["added"], ["added.txt"])
        self.assertEqual(result["changed"], ["same.txt"])
        self.assertEqual(result["removed"], ["gone.txt"])

    def test_identical_snapshot_has_no_changes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "a.txt").write_text("same", encoding="utf-8")
            result = compare_snapshots(snapshot(root), snapshot(root))
        self.assertEqual(result["status"], "no_changes")

    def test_invalid_path_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                snapshot(Path(temp) / "missing")


if __name__ == "__main__":
    unittest.main()
