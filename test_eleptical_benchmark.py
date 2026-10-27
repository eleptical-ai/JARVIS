import unittest
from unittest.mock import patch
import eleptical_benchmark as bench

class BenchmarkTests(unittest.TestCase):
    def test_accepts_loopback(self):
        self.assertEqual(bench.validate_local_url("http://127.0.0.1:11434/"), "http://127.0.0.1:11434")
        self.assertEqual(bench.validate_local_url("http://localhost:11434"), "http://localhost:11434")

    def test_rejects_remote_or_malformed_url(self):
        for url in ("http://192.168.1.2:11434", "https://example.com", "http://localhost:11434/path", "http://user:pass@localhost:11434"):
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    bench.validate_local_url(url)

    def test_query_uses_mocked_local_response(self):
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): return b'{"message":{"content":"local answer"}}'
        with patch.object(bench, "urlopen", return_value=Response()) as mocked:
            answer = bench.query_ollama("hello", "test:1b", "http://127.0.0.1:11434", 1)
        self.assertEqual(answer, "local answer")
        self.assertTrue(mocked.call_args.args[0].full_url.endswith("/api/chat"))

if __name__ == "__main__":
    unittest.main()
