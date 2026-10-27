"""Regression tests for the local Ollama model router's safety boundaries."""
import io
import json
import unittest
from unittest.mock import patch

import eleptical_model_router as router


class ModelRouterValidationTests(unittest.TestCase):
    def test_only_loopback_ollama_endpoint_is_allowed(self):
        for endpoint in ("https://127.0.0.1:11434", "http://example.com:11434", "http://127.0.0.1:11434/path"):
            with self.subTest(endpoint=endpoint), self.assertRaises(ValueError):
                router._root(endpoint)

    def test_timeout_must_be_bounded_positive_number(self):
        for timeout in (0, -1, 301, True, "5"):
            with self.subTest(timeout=timeout), self.assertRaises(ValueError):
                router.chat("hello", timeout=timeout)

    def test_malformed_ollama_message_object_falls_back_to_router_error(self):
        response = io.BytesIO(json.dumps({"message": "not-an-object"}).encode())
        response.__enter__ = lambda: response
        response.__exit__ = lambda *args: False
        with patch.object(router, "installed_models", return_value=["qwen2.5:3b"]), patch.object(
            router, "urlopen", return_value=response
        ):
            with self.assertRaises(router.RouterError):
                router.chat("hello")

    def test_installed_models_ignores_empty_names_and_non_list_payload(self):
        response = io.BytesIO(json.dumps({"models": [
            {"name": " qwen2.5:3b "}, {"name": " "}, {"name": 42}, None
        ]}).encode())
        response.__enter__ = lambda: response
        response.__exit__ = lambda *args: False
        with patch.object(router, "urlopen", return_value=response):
            self.assertEqual(router.installed_models(), ["qwen2.5:3b"])

        response = io.BytesIO(json.dumps({"models": {"name": "invalid"}}).encode())
        response.__enter__ = lambda: response
        response.__exit__ = lambda *args: False
        with patch.object(router, "urlopen", return_value=response):
            self.assertEqual(router.installed_models(), [])

    def test_health_check_reports_models_without_claiming_inference(self):
        response = io.BytesIO(json.dumps({"models": [{"name": "qwen2.5:3b"}, {"name": "  "}]}).encode())
        response.__enter__ = lambda: response
        response.__exit__ = lambda *args: False
        with patch.object(router, "urlopen", return_value=response):
            result = router.health_check()
        self.assertTrue(result["ok"])
        self.assertEqual(result["models"], ["qwen2.5:3b"])
        self.assertFalse(result["inference_tested"])

    def test_health_check_handles_unavailable_engine(self):
        from urllib.error import URLError
        with patch.object(router, "urlopen", side_effect=URLError("offline")):
            result = router.health_check()
        self.assertFalse(result["ok"])
        self.assertEqual(result["models"], [])
        self.assertNotIn("offline", result["reason"])

    def test_health_check_rejects_unbounded_timeout(self):
        for timeout in (0, -1, 301, True, "3"):
            with self.subTest(timeout=timeout), self.assertRaises(ValueError):
                router.health_check(timeout=timeout)


if __name__ == "__main__":
    unittest.main()
