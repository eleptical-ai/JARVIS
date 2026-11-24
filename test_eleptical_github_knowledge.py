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
        secret = "sk-proj-abcdefghijklmnopqrstuvwxyz1234567890"
        cleaned = self.assert_secret_removed(
            f"OPENAI_API_KEY={secret}\napi_key: {secret}\nTOKEN={secret}", secret
        )
        self.assertEqual(cleaned.count("[REDACTED]"), 3)

    def test_quoted_json_and_shell_assignments_keep_valid_value_quotes(self):
        source = '{"api_key": "private-value-123", "password": \'another-secret-456\'}'
        cleaned = clean_text(source)
        self.assertEqual(
            json.loads(cleaned),
            {"api_key": "[REDACTED]", "password": "[REDACTED]"},
        )

    def test_authorization_headers_and_common_provider_tokens_are_redacted(self):
        samples = [
            "Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.payload.signature",
            "Slack xoxb-1234567890-abcdefghij",
            "Google AIza123456789012345678901234567890123",
            "AWS_ACCESS_KEY_ID=AKIA1234567890ABCDEF",
            "GitLab glpat-abcdefghijklmnopqrstuvwxyz123456",
        ]
        for source in samples:
            with self.subTest(source=source):
                cleaned = clean_text(source)
                self.assertNotIn("eyJhbGci", cleaned)
                self.assertNotIn("xoxb-", cleaned)
                self.assertNotIn("AIza", cleaned)
                self.assertNotIn("AKIA", cleaned)
                self.assertNotIn("glpat-", cleaned)

    def test_github_tokens_and_private_key_blocks_are_redacted(self):
        github_token = "ghp_abcdefghijklmnopqrstuvwxyz1234567890"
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
        self.assertIn("[REDACTED_TOKEN]", cleaned)
        self.assertIn("[REDACTED_PRIVATE_KEY]", cleaned)

    def test_ordinary_security_documentation_is_preserved(self):
        source = (
            "API key rotation is important. Keep a token budget of 4096. "
            "Document secret management and use Authorization headers."
        )
        self.assertEqual(clean_text(source), source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
