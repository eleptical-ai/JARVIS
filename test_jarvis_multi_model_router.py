"""Tests for configurable hybrid provider routing."""
import os
import unittest
from unittest.mock import patch

import jarvis_multi_model_router as router


class HybridRouterTests(unittest.TestCase):
    def test_reports_unconfigured_when_no_keys_exist(self):
        with patch.dict(os.environ, {}, clear=True):
            answer, error, provider = router.route_chat("hello", "system")
        self.assertIsNone(answer)
        self.assertEqual(error, "HYBRID_AI_NOT_CONFIGURED")
        self.assertIsNone(provider)

    def test_routes_to_only_configured_provider(self):
        with patch.dict(os.environ, {"DEEPSEEK_API_KEY": "test-key"}, clear=True), \
             patch.object(router, "_openai_compatible", return_value="hello from DeepSeek") as mocked:
            answer, error, provider = router.route_chat("hello", "system")
        self.assertEqual(answer, "hello from DeepSeek")
        self.assertIsNone(error)
        self.assertEqual(provider, "deepseek")
        mocked.assert_called_once()

    def test_free_only_mode_uses_local_ollama_without_api_keys(self):
        with patch.dict(os.environ, {"JARVIS_AI_FREE_ONLY": "true"}, clear=True), \
             patch.object(router, "_openai_compatible", return_value="local answer") as mocked:
            answer, error, provider = router.route_chat("hello", "system")
        self.assertEqual((answer, error, provider), ("local answer", None, "ollama"))
        mocked.assert_called_once()
        self.assertIn("127.0.0.1:11434/v1/chat/completions", mocked.call_args.args[0])

    def test_prefers_claude_for_code_tasks_when_configured(self):
        with patch.dict(os.environ, {
            "ANTHROPIC_API_KEY": "claude-test",
            "DEEPSEEK_API_KEY": "deepseek-test",
        }, clear=True), patch.object(router, "_anthropic", return_value="reviewed") as mocked:
            answer, error, provider = router.route_chat("Please review this code", "system")
        self.assertEqual((answer, error, provider), ("reviewed", None, "claude"))
        mocked.assert_called_once()


if __name__ == "__main__":
    unittest.main()
