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

    def test_free_only_mode_uses_local_ollama_when_explicitly_enabled(self):
        env = {"JARVIS_AI_FREE_ONLY": "true", "JARVIS_OLLAMA_ENABLED": "true"}
        with patch.dict(os.environ, env, clear=True), \
             patch.object(router, "_openai_compatible", return_value="local answer") as mocked:
            answer, error, provider = router.route_chat("hello", "system")
        self.assertEqual((answer, error, provider), ("local answer", None, "ollama"))
        mocked.assert_called_once()
        self.assertEqual(mocked.call_args.args[0], "http://127.0.0.1:11434/v1")

    def test_free_mode_registers_configured_hosted_free_tier_providers(self):
        env = {
            "JARVIS_AI_FREE_ONLY": "true",
            "JARVIS_OLLAMA_ENABLED": "true",
            "GEMINI_API_KEY": "gemini-test",
            "GROQ_API_KEY": "groq-test",
            "OPENROUTER_API_KEY": "openrouter-test",
            "MISTRAL_API_KEY": "mistral-test",
        }
        with patch.dict(os.environ, env, clear=True):
            configured = router._configured_providers()
        self.assertEqual(set(configured), {"ollama", "gemini", "groq", "openrouter", "mistral"})
        self.assertEqual(configured["openrouter"]["model"], "openrouter/free")

    def test_free_mode_does_not_assume_ollama_exists_on_cloud_host(self):
        env = {"JARVIS_AI_FREE_ONLY": "true", "GEMINI_API_KEY": "gemini-test"}
        with patch.dict(os.environ, env, clear=True):
            configured = router._configured_providers()
        self.assertEqual(set(configured), {"gemini"})

    def test_free_mode_without_hosted_keys_and_without_ollama_is_unconfigured(self):
        with patch.dict(os.environ, {"JARVIS_AI_FREE_ONLY": "true"}, clear=True):
            configured = router._configured_providers()
            answer, error, provider = router.route_chat("hello", "system")
        self.assertEqual(configured, {})
        self.assertEqual((answer, error, provider), (None, "HYBRID_AI_NOT_CONFIGURED", None))

    def test_free_mode_automatically_falls_back_from_ollama_to_gemini(self):
        from urllib.error import URLError
        env = {"JARVIS_AI_FREE_ONLY": "true", "JARVIS_OLLAMA_ENABLED": "true", "GEMINI_API_KEY": "gemini-test"}
        with patch.dict(os.environ, env, clear=True), patch.object(router, "_openai_compatible", side_effect=[URLError("offline"), "gemini answer"]) as mocked:
            answer, error, provider = router.route_chat("hello", "system")
        self.assertEqual((answer, error, provider), ("gemini answer", None, "gemini"))
        self.assertEqual(mocked.call_count, 2)
        self.assertIn("generativelanguage.googleapis.com", mocked.call_args.args[0])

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
