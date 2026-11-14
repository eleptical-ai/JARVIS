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

    def test_freellmapi_is_opt_in_in_free_only_mode_and_uses_auto_model(self):
        env = {
            "JARVIS_AI_FREE_ONLY": "true",
            "FREELLMAPI_API_KEY": "unified-test-key",
        }
        with patch.dict(os.environ, env, clear=True):
            self.assertNotIn("freellmapi", router._configured_providers())
        env["JARVIS_FREELLMAPI_FREE_ONLY_CONFIRMED"] = "true"
        with patch.dict(os.environ, env, clear=True), \
             patch.object(router, "_openai_compatible", return_value="FreeLLMAPI answer") as mocked:
            configured = router._configured_providers()
            answer, error, provider = router.route_chat("hello", "system")
        self.assertEqual(set(configured), {"freellmapi"})
        self.assertEqual((answer, error, provider), ("FreeLLMAPI answer", None, "freellmapi"))
        self.assertEqual(mocked.call_args.args[0], "http://127.0.0.1:3001/v1")
        self.assertEqual(mocked.call_args.args[1], "unified-test-key")
        self.assertEqual(mocked.call_args.args[2], "auto")

    def test_freellmapi_uses_configured_remote_base_url_and_model(self):
        env = {
            "FREELLMAPI_API_KEY": "unified-test-key",
            "FREELLMAPI_BASE_URL": "https://gateway.example/v1/",
            "FREELLMAPI_MODEL": "qwen3-coder",
        }
        with patch.dict(os.environ, env, clear=True), \
             patch.object(router, "_openai_compatible", return_value="ok") as mocked:
            answer, error, provider = router.route_chat("hello", "system")
        self.assertEqual((answer, error, provider), ("ok", None, "freellmapi"))
        self.assertEqual(mocked.call_args.args[:3], ("https://gateway.example/v1", "unified-test-key", "qwen3-coder"))

    def test_freellmapi_allows_plain_http_only_for_loopback(self):
        self.assertEqual(router._validated_freellmapi_base_url("http://127.0.0.1:3001/v1/"), "http://127.0.0.1:3001/v1")
        self.assertEqual(router._validated_freellmapi_base_url("http://localhost:3001/v1"), "http://localhost:3001/v1")
        self.assertEqual(router._validated_freellmapi_base_url("http://[::1]:3001/v1"), "http://[::1]:3001/v1")

    def test_freellmapi_requires_https_for_remote_gateways(self):
        self.assertEqual(router._validated_freellmapi_base_url("https://gateway.example/v1/"), "https://gateway.example/v1")
        for url in ("http://gateway.example/v1", "ftp://gateway.example/v1", "https:///missing-host",
                    "https://user:password@gateway.example/v1", "https://gateway.example/v1?token=leak",
                    "https://gateway.example/v1#fragment", "http://192.0.2.10/v1"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                router._validated_freellmapi_base_url(url)

    def test_insecure_freellmapi_url_fails_closed_before_sending_token(self):
        env = {
            "FREELLMAPI_API_KEY": "must-not-leak",
            "FREELLMAPI_BASE_URL": "http://gateway.example/v1",
        }
        with (patch.dict(os.environ, env, clear=True),
              patch.object(router, "_openai_compatible") as mocked):
            answer, error, provider = router.route_chat("hello", "system")
        self.assertIsNone(answer)
        self.assertEqual(provider, None)
        self.assertIn("freellmapi:ValueError", error)
        mocked.assert_not_called()

    def test_freellmapi_can_fall_back_to_next_free_provider(self):
        from urllib.error import URLError
        env = {
            "JARVIS_AI_FREE_ONLY": "true",
            "JARVIS_FREELLMAPI_FREE_ONLY_CONFIRMED": "true",
            "FREELLMAPI_API_KEY": "unified-test-key",
            "GEMINI_API_KEY": "gemini-test",
        }
        with patch.dict(os.environ, env, clear=True), \
             patch.object(router, "_openai_compatible", side_effect=[URLError("offline"), "Gemini fallback"]) as mocked:
            answer, error, provider = router.route_chat("hello", "system")
        self.assertEqual((answer, error, provider), ("Gemini fallback", None, "gemini"))
        self.assertEqual(mocked.call_count, 2)

if __name__ == "__main__":
    unittest.main()
