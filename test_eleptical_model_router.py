"""Unit tests for the Eleptical local multi-model router."""
import unittest
from unittest.mock import patch
import eleptical_model_router as router

class RouterTests(unittest.TestCase):
    def test_routes_tasks(self):
        self.assertEqual(router.detect_task("Write a Python function"), "coding")
        self.assertEqual(router.detect_task("calculate the LCM"), "math")
        self.assertEqual(router.detect_task("Translate this into Hindi"), "multilingual")
        self.assertEqual(router.detect_task("Summarize this report"), "summarization")
        self.assertEqual(router.detect_task("Tell me a story"), "general")

    def test_filters_candidates_to_installed_models(self):
        task, candidates = router.select_candidates("write Python code", available=["qwen2.5:3b", "other:latest"])
        self.assertEqual(task, "coding")
        self.assertEqual(candidates, ["qwen2.5:3b", "other:latest"])

    def test_rejects_remote_endpoint(self):
        with self.assertRaises(ValueError):
            router._root("http://example.com:11434")

    def test_auto_fallback_after_first_model_fails(self):
        calls = []
        def fake_urlopen(request, timeout):
            calls.append(request.full_url)
            class Response:
                def __enter__(self): return self
                def __exit__(self, *args): return False
                def read(self):
                    if request.full_url.endswith("/api/tags"):
                        return b'{"models":[{"name":"qwen2.5-coder:3b"},{"name":"deepseek-coder:1.3b"}]}'
                    body = __import__("json").loads(request.data.decode())
                    if body["model"] == "qwen2.5-coder:3b":
                        raise __import__("urllib.error", fromlist=["HTTPError"]).HTTPError(request.full_url, 500, "failed", {}, None)
                    return b'{"message":{"content":"fallback answer"}}'
            return Response()
        with patch.object(router, "urlopen", side_effect=fake_urlopen):
            result = router.chat("write Python code", timeout=1)
        self.assertEqual(result["model"], "deepseek-coder:1.3b")
        self.assertTrue(result["fallback_used"])
        self.assertEqual(result["answer"], "fallback answer")

if __name__ == "__main__":
    unittest.main()
