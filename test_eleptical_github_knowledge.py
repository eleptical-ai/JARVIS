"""Regression tests for secret redaction in untrusted public documentation."""
import json
import unittest

from eleptical_github_knowledge import clean_text


class KnowledgeSecretRedaction(unittest.TestCase):
    def assert_secret_removed(self, source: str, secret: str) -> str:
        cleaned = clean_text(source)
        self.assertNotIn(secret, cleaned)
        return cleaned

    def test_unquoted_and_environment_assignment_values_are_redacted(self):
        secret = "sk-proj-" + "a" * 36
        cleaned = self.assert_secret_removed(
            f"OPENAI_API_KEY={secret}\napi_key: {secret}\nTOKEN={secret}", secret
        )
        self.assertEqual(cleaned.count("[REDACTED]"), 3)

    def test_quoted_json_assignments_keep_valid_value_quotes(self):
        source = '{"api_key": "private-value-123", "password": "another-secret-456"}'
        cleaned = clean_text(source)
        self.assertEqual(
            json.loads(cleaned),
            {"api_key": "[REDACTED]", "password": "[REDACTED]"},
        )

    def test_authorization_headers_and_common_provider_tokens_are_redacted(self):
        samples = [
            "Authorization: Bearer " + "b" * 40,
            "Slack xoxb-" + "1" * 10 + "-" + "c" * 10,
            "Google AIza" + "D" * 35,
            "AWS_ACCESS_KEY_ID=AKIA" + "A" * 16,
            "GitLab glpat-" + "e" * 30,
        ]
        for source in samples:
            with self.subTest(source=source):
                cleaned = clean_text(source)
                for marker in ("Bearer " + "b" * 12, "xoxb-", "AIza", "AKIA", "glpat-"):
                    self.assertNotIn(marker, cleaned)

    def test_github_tokens_and_private_key_blocks_are_redacted(self):
        github_token = "ghp_" + "f" * 36
        private_key = (
            "-----BEGIN OPENSSH PRIVATE KEY-----\n"
            "synthetic-private-key-material\n"
            "-----END OPENSSH PRIVATE KEY-----"
        )
        cleaned = self.assert_secret_removed(
            f"token: {github_token}\n{private_key}",
            "synthetic-private-key-material",
        )
        self.assertNotIn(github_token, cleaned)
        self.assertIn("[REDACTED]", cleaned)
        self.assertIn("[REDACTED_PRIVATE_KEY]", cleaned)

    def test_ordinary_security_documentation_is_preserved(self):
        source = (
            "API key rotation is important. Keep a token budget of 4096. "
            "Document secret management and use Authorization headers."
        )
        self.assertEqual(clean_text(source), source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
