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
            "CLOUDFLARE_API_TOKEN": "cf-test",
            "CLOUDFLARE_ACCOUNT_ID": "account_12345678",
            "COHERE_API_KEY": "cohere-test",
            "JARVIS_ENABLE_COHERE_FREE_TIER": "true",
        }
        with patch.dict(os.environ, env, clear=True):
            configured = router._configured_providers()
        self.assertEqual(set(configured), {"ollama", "gemini", "groq", "openrouter", "mistral", "cloudflare", "cohere"})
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


    def test_cloudflare_provider_uses_account_scoped_openai_compatible_endpoint(self):
        with patch.dict(os.environ, {
            "CLOUDFLARE_API_TOKEN": "cf-test",
            "CLOUDFLARE_ACCOUNT_ID": "account_12345678",
            "JARVIS_AI_FREE_ONLY": "true",
        }, clear=True), patch.object(router, "_openai_compatible", return_value="cf answer") as mocked:
            answer, error, provider = router.route_chat("hello", "system")
        self.assertEqual((answer, error, provider), ("cf answer", None, "cloudflare"))
        self.assertIn("/accounts/account_12345678/ai/v1", mocked.call_args.args[0])

    def test_cohere_requires_explicit_free_tier_opt_in(self):
        with patch.dict(os.environ, {
            "COHERE_API_KEY": "cohere-test",
            "JARVIS_AI_FREE_ONLY": "true",
        }, clear=True):
            self.assertNotIn("cohere", router._configured_providers())
        with patch.dict(os.environ, {
            "COHERE_API_KEY": "cohere-test",
            "JARVIS_ENABLE_COHERE_FREE_TIER": "true",
            "JARVIS_AI_FREE_ONLY": "true",
        }, clear=True):
            self.assertIn("cohere", router._configured_providers())

    def test_paid_providers_never_enter_free_only_registry(self):
        with patch.dict(os.environ, {
            "JARVIS_AI_FREE_ONLY": "true",
            "OPENAI_API_KEY": "paid-openai",
            "ANTHROPIC_API_KEY": "paid-claude",
            "DEEPSEEK_API_KEY": "paid-deepseek",
        }, clear=True):
            configured = router._configured_providers()
        self.assertEqual(configured, {})

    def test_prefers_claude_for_code_tasks_when_configured(self):
        with patch.dict(os.environ, {
            "ANTHROPIC_API_KEY": "claude-test",
            "DEEPSEEK_API_KEY": "deepseek-test",
        }, clear=True), patch.object(router, "_anthropic", return_value="reviewed") as mocked:
            answer, error, provider = router.route_chat("Please review this code", "system")
        self.assertEqual((answer, error, provider), ("reviewed", None, "claude"))
        mocked.assert_called_once()

    def test_malformed_provider_response_is_rejected_without_crashing(self):
        import io
        response = io.BytesIO(b'{"choices": "invalid"}')
        response.__enter__ = lambda: response
        response.__exit__ = lambda *args: False
        with patch.object(router, "urlopen", return_value=response):
            with self.assertRaises(ValueError):
                router._openai_compatible("https://provider.invalid/v1", "test-key", "model", "system", "hello")

    def test_provider_type_error_does_not_prevent_fallback(self):
        with patch.object(router, "_configured_providers", return_value={
            "gemini": {"call": lambda system, message: (_ for _ in ()).throw(TypeError("bad payload"))},
            "groq": {"call": lambda system, message: "fallback answer"},
        }), patch.object(router, "_preferred_order", return_value=["gemini", "groq"]):
            answer, error, provider = router.route_chat("hello", "system")
        self.assertEqual((answer, error, provider), ("fallback answer", None, "groq"))

    def test_timeout_environment_is_bounded(self):
        with patch.dict(os.environ, {"JARVIS_AI_TIMEOUT_SECONDS": "9999"}, clear=True):
            self.assertEqual(router._timeout_seconds(), 120)
        with patch.dict(os.environ, {"JARVIS_AI_TIMEOUT_SECONDS": "not-a-number"}, clear=True):
            self.assertEqual(router._timeout_seconds(), 45)


if __name__ == "__main__":
    unittest.main()
