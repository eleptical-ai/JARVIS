"""Regression tests for desktop server URL validation."""
import unittest
from jarvis_client_utils import normalize_server_url


class ServerUrlTests(unittest.TestCase):
    def test_normalizes_valid_https_url(self):
        self.assertEqual(normalize_server_url(" https://example.com/ "), "https://example.com")

    def test_allows_explicit_local_development_http(self):
        self.assertEqual(normalize_server_url("http://localhost:8080/"), "http://localhost:8080")
        self.assertEqual(normalize_server_url("http://127.0.0.1:8080"), "http://127.0.0.1:8080")

    def test_rejects_insecure_remote_or_malformed_urls(self):
        for value in (
            "http://example.com", "file:///etc/passwd", "https://user:pass@example.com",
            "https://example.com?token=secret", "https://example.com/#frag",
            "https://example.com:bad", "", "https://example.com with-space",
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    normalize_server_url(value)


if __name__ == "__main__":
    unittest.main()
