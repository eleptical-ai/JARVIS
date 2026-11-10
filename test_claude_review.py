import importlib.util
import os
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location("claude_review", "scripts/claude_review.py")
claude_review = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(claude_review)


class ClaudeReviewSafetyTests(unittest.TestCase):
    def test_missing_api_key_exits_before_git_or_network(self):
        with patch.dict(os.environ, {"BASE_REF": "main", "HEAD_REF": "feature/test"}, clear=False):
            os.environ.pop("ANTHROPIC_API_KEY", None)
            with patch.object(claude_review.subprocess, "run") as git_run, patch.object(
                claude_review, "urlopen"
            ) as network:
                self.assertEqual(claude_review.main(), 2)
                git_run.assert_not_called()
                network.assert_not_called()

    def test_default_branch_cannot_be_proposed_head(self):
        with patch.dict(os.environ, {
            "BASE_REF": "main", "HEAD_REF": "main", "ANTHROPIC_API_KEY": "test-key"
        }):
            with patch.object(claude_review.subprocess, "run") as git_run:
                self.assertEqual(claude_review.main(), 2)
                git_run.assert_not_called()

    def test_common_token_patterns_are_redacted(self):
        sample = (
            "Authorization: Bearer token-value\n"
            "OPENAI_API_KEY=sk-1234567890abcdefghijklmnop\n"
            "github_pat_abcdefghijklmnopqrstuvwxyz123456"
        )
        for pattern, replacement in claude_review.SECRET_PATTERNS:
            sample = pattern.sub(replacement, sample)
        self.assertNotIn("token-value", sample)
        self.assertNotIn("sk-1234567890abcdefghijklmnop", sample)
        self.assertNotIn("github_pat_abcdefghijklmnopqrstuvwxyz123456", sample)
        self.assertIn("[REDACTED", sample)

    def test_sensitive_path_names_are_excluded(self):
        changed = [
            ".env.production", "config/credentials.json", "memory.json",
            "jarvis_cloud.py", "docs/README.md",
        ]
        excluded = [p for p in changed if any(token in p.lower() for token in (
            ".env", "secrets", "credentials", "private_key", "id_rsa", "memory.json",
        ))]
        self.assertEqual(excluded, [".env.production", "config/credentials.json", "memory.json"])
        self.assertIn("jarvis_cloud.py", [p for p in changed if p not in excluded])

    def test_diff_limit_is_bounded(self):
        self.assertEqual(claude_review.MAX_DIFF_CHARS, 28000)
        self.assertLessEqual(claude_review.MAX_DIFF_CHARS, 30000)


if __name__ == "__main__":
    unittest.main()
