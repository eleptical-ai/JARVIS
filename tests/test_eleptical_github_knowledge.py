import contextlib
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from eleptical_github_knowledge import clean_text, main, normalize_repo, sha256_file


class GitHubKnowledgeTests(unittest.TestCase):
    def test_normalizes_repo(self):
        self.assertEqual(normalize_repo(" owner/project/ "), "owner/project")

    def test_rejects_url_instead_of_repo_slug(self):
        with self.assertRaises(ValueError):
            normalize_repo("https://github.com/owner/project")

    def test_redacts_common_github_token_shape(self):
        cleaned = clean_text("token = 'github_pat_ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'")
        self.assertIn("[REDACTED", cleaned)

    def test_redacts_unquoted_and_environment_secret_assignments(self):
        secret = "sk-proj-" + "a" * 36
        cleaned = clean_text(
            f"OPENAI_API_KEY={secret}\napi_key: {secret}\nTOKEN={secret}"
        )
        self.assertNotIn(secret, cleaned)
        self.assertEqual(cleaned.count("[REDACTED]"), 3)

    def test_redacts_json_secret_values_and_preserves_valid_json(self):
        source = '{"api_key": "private-value-123", "password": "another-secret-456"}'
        self.assertEqual(
            json.loads(clean_text(source)),
            {"api_key": "[REDACTED]", "password": "[REDACTED]"},
        )

    def test_redacts_authorization_headers_and_common_provider_tokens(self):
        samples = [
            "Authorization: Bearer " + "b" * 40,
            "Slack xoxb-" + "1" * 10 + "-" + "c" * 10,
            "Google AIza" + "D" * 35,
            "AWS_ACCESS_KEY_ID=AKIA" + "A" * 16,
            "GitLab glpat-" + "e" * 30,
        ]
        markers = ("Bearer " + "b" * 12, "xoxb-", "AIza", "AKIA", "glpat-")
        for source, marker in zip(samples, markers):
            with self.subTest(source=source):
                self.assertNotIn(marker, clean_text(source))

    def test_redacts_github_tokens_and_multiline_private_key_blocks(self):
        github_token = "ghp_" + "f" * 36
        private_key = (
            "-----BEGIN OPENSSH " + "PRIVATE KEY-----\n"
            + "synthetic-" + "private-key-material\n"
            + "-----END OPENSSH " + "PRIVATE KEY-----"
        )
        cleaned = clean_text(f"token: {github_token}\n{private_key}")
        self.assertNotIn(github_token, cleaned)
        self.assertNotIn("synthetic-" + "private-key-material", cleaned)
        self.assertIn("[REDACTED]", cleaned)
        self.assertIn("[REDACTED_PRIVATE_KEY]", cleaned)

    def test_redacts_url_userinfo_and_jwt_credentials(self):
        password = "p" * 24
        jwt = ".".join(("eyJ" + "a" * 16, "eyJ" + "b" * 16, "c" * 32))
        source = f"https://automation-user:{password}@example.invalid/path\n{jwt}"
        cleaned = clean_text(source)
        self.assertNotIn(password, cleaned)
        self.assertNotIn(jwt, cleaned)
        self.assertIn("https://[REDACTED]@example.invalid/path", cleaned)
        self.assertIn("[REDACTED_TOKEN]", cleaned)

    def test_preserves_ordinary_security_documentation(self):
        source = (
            "API key rotation is important. Keep a token budget of 4096. "
            "Document secret management and use Authorization headers."
        )
        self.assertEqual(clean_text(source), source)

    def test_sha256_file_matches_standard_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.bin"
            path.write_bytes(b"eleptical-checksum-test")
            self.assertEqual(sha256_file(path), hashlib.sha256(path.read_bytes()).hexdigest())

    def test_manifest_records_corpus_size_and_sha256(self):
        record = {
            "repo": "owner/project",
            "path": "README.md",
            "revision": "2026-01-01T00:00:00Z",
            "license": "mit",
            "source_url": "https://github.com/owner/project/blob/main/README.md",
            "content": "A reviewed documentation example with enough content to store.",
            "content_type": "public_documentation",
            "weights_downloaded": False,
            "review_status": "needs_review_before_finetuning",
        }
        summary = {"repo": "owner/project", "license": "mit", "files_collected": 1}
        with tempfile.TemporaryDirectory() as tmp:
            corpus = Path(tmp) / "corpus.jsonl"
            manifest_path = Path(tmp) / "manifest.json"
            args = [
                "eleptical_github_knowledge.py",
                "--repos", "owner/project",
                "--output", str(corpus),
                "--manifest", str(manifest_path),
            ]
            with patch("sys.argv", args), patch(
                "eleptical_github_knowledge.collect_repo",
                return_value=([record], summary),
            ), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(), 0)
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(manifest["corpus_file"], corpus.name)
            self.assertEqual(manifest["corpus_bytes"], corpus.stat().st_size)
            self.assertEqual(manifest["corpus_sha256"], hashlib.sha256(corpus.read_bytes()).hexdigest())
            self.assertEqual(manifest["records"], 1)


if __name__ == "__main__":
    unittest.main()
