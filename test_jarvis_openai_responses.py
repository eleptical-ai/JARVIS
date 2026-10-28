"""Unit tests for the JARVIS OpenAI Responses adapter."""
import json, unittest
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError
import jarvis_openai_responses as adapter

class OpenAIResponsesTests(unittest.TestCase):
    def test_chat_posts_to_responses_endpoint_and_parses_text(self):
        old = adapter.OPENAI_REASONING_EFFORT
        adapter.OPENAI_REASONING_EFFORT = "medium"
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps({"output":[{"type":"message","content":[{"type":"output_text","text":"Hello JARVIS","annotations":[]}]}]}).encode()
        try:
            with patch.object(adapter, "urlopen", return_value=response) as mocked:
                answer, error, citations = adapter.responses_chat("Hi", "System", "test-key", "test-model")
            self.assertEqual(answer, "Hello JARVIS"); self.assertIsNone(error); self.assertEqual(citations, [])
            req = mocked.call_args.args[0]
            self.assertTrue(req.full_url.endswith("/responses"))
            self.assertEqual(req.get_header("Authorization"), "Bearer test-key")
            self.assertEqual(json.loads(req.data.decode())["reasoning"]["effort"], "medium")
        finally:
            adapter.OPENAI_REASONING_EFFORT = old

    def test_research_enables_web_search_and_extracts_citations(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps({"output":[{"type":"message","content":[{"type":"output_text","text":"Finding","annotations":[{"type":"url_citation","url":"https://example.com/source","title":"Example"}]}]}]}).encode()
        with patch.object(adapter, "urlopen", return_value=response) as mocked:
            answer, error, citations = adapter.responses_chat("topic", "System", "test-key", "test-model", research=True)
        self.assertEqual(answer, "Finding"); self.assertIsNone(error)
        self.assertEqual(citations, [{"url":"https://example.com/source","title":"Example"}])
        self.assertEqual(json.loads(mocked.call_args.args[0].data.decode())["tools"], [{"type":"web_search"}])

    def test_missing_key_and_invalid_reasoning_effort_fail_closed(self):
        self.assertEqual(adapter.responses_chat("Hi", "S", "", "m")[1], "CLOUD_AI_NOT_CONFIGURED")
        old = adapter.OPENAI_REASONING_EFFORT; adapter.OPENAI_REASONING_EFFORT = "impossible"
        try: self.assertEqual(adapter.responses_chat("Hi", "S", "k", "m")[1], "INVALID_OPENAI_REASONING_EFFORT")
        finally: adapter.OPENAI_REASONING_EFFORT = old

    def test_rate_limit_error_is_reported_without_provider_body(self):
        exc = HTTPError("https://api.openai.com/v1/responses", 429, "rate limited", {}, None)
        with patch.object(adapter, "urlopen", side_effect=exc):
            answer, error, citations = adapter.responses_chat("Hi", "S", "key", "m")
        self.assertIsNone(answer)
        self.assertEqual(error, "AI_PROVIDER_HTTP_429")
        self.assertEqual(citations, [])

    def test_timeout_returns_bounded_error(self):
        with patch.object(adapter, "urlopen", side_effect=TimeoutError("secret details")):
            answer, error, citations = adapter.responses_chat("Hi", "S", "key", "m")
        self.assertIsNone(answer)
        self.assertEqual(error, "AI_PROVIDER_ERROR_TimeoutError")
        self.assertNotIn("secret details", error)
        self.assertEqual(citations, [])

    def test_malformed_json_response_returns_safe_error(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b"{not valid json"
        with patch.object(adapter, "urlopen", return_value=response):
            answer, error, citations = adapter.responses_chat("Hi", "S", "key", "m")
        self.assertIsNone(answer)
        self.assertEqual(error, "AI_PROVIDER_ERROR_JSONDecodeError")
        self.assertEqual(citations, [])

    def test_non_object_json_response_is_rejected(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b"[]"
        with patch.object(adapter, "urlopen", return_value=response):
            answer, error, citations = adapter.responses_chat("Hi", "S", "key", "m")
        self.assertIsNone(answer)
        self.assertEqual(error, "AI_PROVIDER_INVALID_RESPONSE")
        self.assertEqual(citations, [])

    def test_oversized_response_is_rejected(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b"x" * 2_000_001
        with patch.object(adapter, "urlopen", return_value=response):
            answer, error, citations = adapter.responses_chat("Hi", "S", "key", "m")
        self.assertIsNone(answer)
        self.assertEqual(error, "AI_PROVIDER_RESPONSE_TOO_LARGE")
        self.assertEqual(citations, [])


    def test_malformed_timeout_configuration_uses_safe_default(self):
        self.assertEqual(adapter._bounded_timeout("not-a-number"), 45)
        self.assertEqual(adapter._bounded_timeout("-10"), 5)
        self.assertEqual(adapter._bounded_timeout("999"), 90)

    def test_server_error_is_reported_without_provider_body(self):
        exc = HTTPError("https://api.openai.com/v1/responses", 503, "provider secret diagnostic", {}, None)
        with patch.object(adapter, "urlopen", side_effect=exc):
            answer, error, citations = adapter.responses_chat("Hi", "S", "secret-key", "m")
        self.assertIsNone(answer)
        self.assertEqual(error, "AI_PROVIDER_HTTP_503")
        self.assertNotIn("provider secret diagnostic", error)
        self.assertNotIn("secret-key", error)
        self.assertEqual(citations, [])

    def test_http_error_does_not_leak_provider_body(self):
        exc = HTTPError("https://api.openai.com/v1/responses", 401, "no", {}, None)
        with patch.object(adapter, "urlopen", side_effect=exc):
            answer, error, _ = adapter.responses_chat("Hi", "S", "secret-key", "m")
        self.assertIsNone(answer); self.assertEqual(error, "AI_PROVIDER_HTTP_401")
        self.assertNotIn("secret-key", error)

if __name__ == "__main__": unittest.main()
