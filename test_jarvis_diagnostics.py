"""Regression tests for safe local JARVIS diagnostics."""
import tempfile
import unittest
from pathlib import Path

from jarvis_diagnostics import REQUIRED_FILES, collect_diagnostics


class DiagnosticsTests(unittest.TestCase):
    def test_report_is_local_read_only_and_does_not_expose_secrets(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for relative in REQUIRED_FILES:
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("# test fixture", encoding="utf-8")
            report = collect_diagnostics(root)
        self.assertEqual(report["status"], "ok")
        self.assertTrue(all(report["required_files"].values()))
        self.assertFalse(report["privacy"]["network_requests"])
        self.assertFalse(report["privacy"]["reads_secret_values"])
        self.assertFalse(report["privacy"]["reads_chat_history_or_user_documents"])
        self.assertFalse(report["privacy"]["changes_files_or_settings"])
        self.assertNotIn("AI_API_KEY", str(report))
        self.assertNotIn("JARVIS_API_TOKEN", str(report))

    def test_missing_files_are_reported_without_crashing(self):
        with tempfile.TemporaryDirectory() as temp:
            report = collect_diagnostics(temp)
        self.assertEqual(report["status"], "attention_needed")
        self.assertTrue(report["issues"])
        self.assertFalse(any(report["required_files"].values()))


if __name__ == "__main__":
    unittest.main()
