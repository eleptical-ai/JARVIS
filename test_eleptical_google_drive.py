"""Tests for Eleptical's free-first Google Drive staging importer."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import eleptical_google_drive as drive


class DriveImporterTests(unittest.TestCase):
    def test_requires_explicit_valid_folder(self):
        with self.assertRaises(ValueError):
            drive.list_folder("../all", token="token")

    def test_requires_token(self):
        with patch.dict("os.environ", {}, clear=True):
            with self.assertRaises(drive.DriveImportError):
                drive.list_folder("folder_123", token=None)

    def test_lists_only_supported_files_from_folder_query(self):
        response = b'{"files":[{"id":"file_123","name":"notes.txt","mimeType":"text/plain","size":"12"},{"id":"file_456","name":"image.png","mimeType":"image/png","size":"9"}]}'
        with patch.object(drive, "_request", return_value=response) as request:
            rows = drive.list_folder("folder_123", token="token")
        self.assertEqual([x["name"] for x in rows], ["notes.txt"])
        self.assertIn("folder_123", request.call_args.args[0])

    def test_download_rejects_unsupported_mime(self):
        with self.assertRaises(drive.DriveImportError):
            drive.download_text({"id": "file_123", "mimeType": "image/png"}, token="token")

    def test_download_uses_docs_export(self):
        with patch.object(drive, "_request", return_value=b"hello doc") as request:
            text = drive.download_text(
                {"id": "doc_123", "mimeType": "application/vnd.google-apps.document"},
                token="token",
            )
        self.assertEqual(text, "hello doc")
        self.assertIn("/export?", request.call_args.args[0])

    def test_staging_deduplicates_and_never_marks_training_eligible(self):
        files = [
            {"id": "file_123", "name": "a.txt", "mimeType": "text/plain", "webViewLink": "https://drive.google.com/a"},
            {"id": "file_456", "name": "b.txt", "mimeType": "text/plain"},
        ]
        with tempfile.TemporaryDirectory() as tmp, \
             patch.object(drive, "list_folder", return_value=files), \
             patch.object(drive, "download_text", return_value="same content"):
            target = Path(tmp) / "stage.jsonl"
            result = drive.stage_folder("folder_123", target, token="token")
            rows = [json.loads(x) for x in target.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(result["staged"], 1)
        self.assertEqual(result["skipped"], 1)
        self.assertFalse(rows[0]["training_eligible"])
        self.assertTrue(rows[0]["review_required"])
        self.assertEqual(rows[0]["license"], "UNVERIFIED_USER_CONTENT")
        self.assertFalse(result["training_started"])

    def test_invalid_utf8_is_rejected(self):
        with patch.object(drive, "_request", return_value=b"\xff"):
            with self.assertRaises(drive.DriveImportError):
                drive.download_text({"id": "file_123", "mimeType": "text/plain"}, token="token")


if __name__ == "__main__":
    unittest.main()
