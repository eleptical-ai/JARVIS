import json
import tempfile
import unittest
from pathlib import Path

from youtube_transcript_ingest import prepare


class YouTubeTranscriptIngestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.transcript = self.root / "captions.vtt"
        self.manifest = self.root / "source.json"
        self.output = self.root / "retrieval.jsonl"
        self.transcript.write_text(
            "WEBVTT\n\n00:00:01.000 --> 00:00:02.000\n"
            "<c>Hello world.</c>\n\n00:00:02.000 --> 00:00:03.000\n"
            "Hello world.\n\n00:00:03.000 --> 00:00:04.000\n"
            "Second sentence.\n", encoding="utf-8")
        self.manifest.write_text(json.dumps({
            "video_url": "https://www.youtube.com/watch?v=authorizedExample",
            "title": "Example tutorial",
            "creator": "Rights holder",
            "transcript_source": "creator-provided-caption-file",
            "permission_evidence": "permission-record-001",
            "license": "CC BY 4.0",
            "allowed_uses": ["retrieval", "model-training"],
            "rights_verified": True,
            "review_status": "approved"
        }), encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def test_imports_reviewed_transcript_with_attribution(self):
        report = prepare(self.transcript, self.manifest, self.output)
        rows = [json.loads(line) for line in self.output.read_text(encoding="utf-8").splitlines()]
        self.assertGreaterEqual(report["chunks_written"], 1)
        self.assertEqual(report["training_examples_created"], 0)
        self.assertFalse(report["weights_trained"])
        self.assertEqual(rows[0]["creator"], "Rights holder")
        self.assertEqual(rows[0]["source_review_status"], "approved")
        self.assertTrue(rows[0]["transcript_sha256"])
        self.assertIn("Hello world.", rows[0]["content"])
        self.assertIn("Second sentence.", rows[0]["content"])

    def test_rejects_unverified_permission(self):
        manifest = json.loads(self.manifest.read_text(encoding="utf-8"))
        manifest["rights_verified"] = False
        self.manifest.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Permission gate failed"):
            prepare(self.transcript, self.manifest, self.output)
        self.assertFalse(self.output.exists())

    def test_rejects_unapproved_manifest(self):
        manifest = json.loads(self.manifest.read_text(encoding="utf-8"))
        manifest["review_status"] = "pending"
        self.manifest.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "review_status must be approved"):
            prepare(self.transcript, self.manifest, self.output)

    def test_rejects_training_only_permission_without_retrieval(self):
        manifest = json.loads(self.manifest.read_text(encoding="utf-8"))
        manifest["allowed_uses"] = ["model-training"]
        self.manifest.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "allowed_uses must include retrieval"):
            prepare(self.transcript, self.manifest, self.output)

    def test_rejects_non_youtube_url(self):
        manifest = json.loads(self.manifest.read_text(encoding="utf-8"))
        manifest["video_url"] = "https://example.com/video"
        self.manifest.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "HTTPS YouTube URL"):
            prepare(self.transcript, self.manifest, self.output)


if __name__ == "__main__":
    unittest.main()
