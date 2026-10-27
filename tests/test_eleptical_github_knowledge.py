import unittest
from eleptical_github_knowledge import clean_text, normalize_repo


class GitHubKnowledgeTests(unittest.TestCase):
    def test_normalizes_repo(self):
        self.assertEqual(normalize_repo(" owner/project/ "), "owner/project")

    def test_rejects_url_instead_of_repo_slug(self):
        with self.assertRaises(ValueError):
            normalize_repo("https://github.com/owner/project")

    def test_redacts_common_github_token_shape(self):
        cleaned = clean_text("token = 'github_pat_ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'")
        self.assertIn("[REDACTED", cleaned)


if __name__ == "__main__":
    unittest.main()
