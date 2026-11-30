"""Tests for the cloud gateway HTTP auth and health behavior."""
import contextlib
import io
import json
import os
import threading
import tempfile
import unittest
from unittest.mock import patch
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

os.environ.setdefault("JARVIS_API_TOKEN", "test-only-token")
os.environ.setdefault("AI_API_KEY", "")
os.environ.setdefault("JARVIS_MEMORY", os.path.join(tempfile.gettempdir(), "jarvis_cloud_gateway_test_memory.json"))
os.environ.setdefault("CORS_ALLOWED_ORIGINS", "https://addin.example.test")
import jarvis_cloud as cloud


class CloudGatewayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Isolate tests from real deployment environment variables. Render may
        # provide a generated API token and AI key during its build phase.
        cls.original_config = {
            "API_TOKEN": cloud.API_TOKEN,
            "AI_API_KEY": cloud.AI_API_KEY,
            "AI_PROVIDER": cloud.AI_PROVIDER,
            "ALLOWED_ORIGINS": cloud.ALLOWED_ORIGINS,
            "PUBLIC_CHAT_ENABLED": cloud.PUBLIC_CHAT_ENABLED,
        }
        cloud.API_TOKEN = "test-only-token"
        cloud.AI_API_KEY = ""
        cloud.AI_PROVIDER = "openai_compatible"
        cloud.ALLOWED_ORIGINS = {"https://addin.example.test"}
        cloud.PUBLIC_CHAT_ENABLED = True
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), cloud.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = "http://127.0.0.1:%s" % cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        for name, value in cls.original_config.items():
            setattr(cloud, name, value)

    def request(self, path, payload=None, token=None, origin=None):
        data = None if payload is None else json.dumps(payload).encode()
        headers = {}
        if data is not None:
            headers["Content-Type"] = "application/json"
        if token is not None:
            headers["Authorization"] = "Bearer " + token
        if origin:
            headers["Origin"] = origin
        req = Request(self.base + path, data=data, headers=headers, method="GET" if payload is None else "POST")
        try:
            with urlopen(req, timeout=3) as response:
                return response.status, response.headers, json.loads(response.read().decode())
        except HTTPError as exc:
            return exc.code, exc.headers, json.loads(exc.read().decode())

    def test_eleptical_provider_is_local_only_and_routes_to_installed_ollama_model(self):
        old = (cloud.AI_PROVIDER, cloud.AI_MODEL)
        try:
            cloud.AI_PROVIDER = "eleptical"
            cloud.AI_MODEL = "Eleptical Auto"
            self.assertTrue(cloud.ai_is_configured())
            with patch.object(cloud.local_model_router, "chat",
                              return_value={"answer": "Namaste", "provider": "ollama-local",
                                            "model": "qwen2.5:3b", "task": "general"}) as mocked:
                answer, error = cloud.cloud_chat("Hello", {"facts": []})
            self.assertEqual(answer, "Namaste")
            self.assertIsNone(error)
            mocked.assert_called_once()
            self.assertEqual(mocked.call_args.args[0], "Hello")
        finally:
            cloud.AI_PROVIDER, cloud.AI_MODEL = old

    def test_eleptical_provider_never_falls_back_to_cloud_when_local_model_missing(self):
        old = cloud.AI_PROVIDER
        try:
            cloud.AI_PROVIDER = "eleptical"
            with patch.object(cloud.local_model_router, "chat", side_effect=cloud.local_model_router.RouterError("not installed")) as local_mock:
                with patch.object(cloud.multi_model_router, "route_chat") as cloud_router:
                    answer, error = cloud.cloud_chat("Hello", {"facts": []})
                self.assertIsNone(answer)
                self.assertEqual(error, "ELEPTICAL_LOCAL_UNAVAILABLE")
                local_mock.assert_called_once()
                cloud_router.assert_not_called()
        finally:
            cloud.AI_PROVIDER = old

    def test_hybrid_mode_recognizes_free_provider_api_keys(self):
        old_provider = cloud.AI_PROVIDER
        try:
            cloud.AI_PROVIDER = "hybrid"
            with patch.dict(os.environ, {"GROQ_API_KEY": "test-groq-key"}, clear=True):
                self.assertTrue(cloud.ai_is_configured())
            with patch.dict(os.environ, {}, clear=True):
                self.assertFalse(cloud.ai_is_configured())
            with patch.dict(os.environ, {"JARVIS_AI_FREE_ONLY": "true"}, clear=True):
                self.assertFalse(cloud.ai_is_configured())
            with patch.dict(os.environ, {"JARVIS_AI_FREE_ONLY": "true", "JARVIS_OLLAMA_ENABLED": "true"}, clear=True):
                self.assertTrue(cloud.ai_is_configured())
        finally:
            cloud.AI_PROVIDER = old_provider

    def test_openai_responses_provider_routes_normal_chat(self):
        old = (cloud.AI_API_KEY, cloud.AI_PROVIDER, cloud.AI_MODEL)
        try:
            cloud.AI_API_KEY = "test-openai-key"
            cloud.AI_PROVIDER = "openai_responses"
            cloud.AI_MODEL = "test-reasoning-model"
            with patch.object(cloud.openai_responses, "responses_chat",
                              return_value=("OpenAI answer", None, [])) as mocked:
                answer, error = cloud.cloud_chat("Hello", {"facts": []})
            self.assertEqual(answer, "OpenAI answer")
            self.assertIsNone(error)
            mocked.assert_called_once()
            self.assertEqual(mocked.call_args.args[0], "Hello")
            self.assertEqual(mocked.call_args.args[2], "test-openai-key")
            self.assertEqual(mocked.call_args.args[3], "test-reasoning-model")
            self.assertFalse(mocked.call_args.kwargs.get("research", False))
        finally:
            cloud.AI_API_KEY, cloud.AI_PROVIDER, cloud.AI_MODEL = old

    def test_openai_responses_provider_routes_explicit_research(self):
        old = (cloud.AI_API_KEY, cloud.AI_PROVIDER, cloud.AI_MODEL)
        try:
            cloud.AI_API_KEY = "test-openai-key"
            cloud.AI_PROVIDER = "openai_responses"
            cloud.AI_MODEL = "test-reasoning-model"
            with patch.object(cloud.openai_responses, "responses_chat",
                              return_value=("Research answer", None, [{"title": "Source", "url": "https://example.com"}])) as mocked:
                answer, error = cloud.cloud_chat("Deep research: latest battery recycling", {"facts": []})
            self.assertEqual(answer, "Research answer\n\nSources:\n- Source: https://example.com")
            self.assertIsNone(error)
            self.assertEqual(mocked.call_args.args[0], "latest battery recycling")
            self.assertTrue(mocked.call_args.kwargs.get("research"))
        finally:
            cloud.AI_API_KEY, cloud.AI_PROVIDER, cloud.AI_MODEL = old

    def test_anthropic_provider_uses_native_messages_api(self):
        from unittest.mock import patch, MagicMock
        old = (cloud.AI_API_KEY, cloud.AI_PROVIDER, cloud.AI_MODEL, cloud.ANTHROPIC_BASE_URL)
        try:
            cloud.AI_API_KEY = "test-anthropic-key"
            cloud.AI_PROVIDER = "anthropic"
            cloud.AI_MODEL = "claude-test-model"
            cloud.ANTHROPIC_BASE_URL = "https://api.anthropic.example"
            response = MagicMock()
            response.__enter__.return_value.read.return_value = json.dumps({
                "content": [{"type": "text", "text": "Namaste from Claude"}]
            }).encode("utf-8")
            with patch.object(cloud, "urlopen", return_value=response) as mocked:
                answer, error = cloud.cloud_chat("Namaste", {"facts": []})
            self.assertEqual(answer, "Namaste from Claude")
            self.assertIsNone(error)
            request = mocked.call_args.args[0]
            self.assertEqual(request.full_url, "https://api.anthropic.example/v1/messages")
            self.assertEqual(request.get_header("X-api-key"), "test-anthropic-key")
            self.assertEqual(request.get_header("Anthropic-version"), "2023-06-01")
            self.assertNotIn("Authorization", request.headers)
            payload = json.loads(request.data.decode("utf-8"))
            self.assertEqual(payload["model"], "claude-test-model")
            self.assertEqual(payload["messages"][0]["content"], "Namaste")
        finally:
            cloud.AI_API_KEY, cloud.AI_PROVIDER, cloud.AI_MODEL, cloud.ANTHROPIC_BASE_URL = old

    def test_direct_cloud_provider_response_read_is_bounded(self):
        from unittest.mock import patch

        old = (cloud.AI_API_KEY, cloud.AI_PROVIDER, cloud.AI_MODEL,
               cloud.AI_BASE_URL, cloud.ANTHROPIC_BASE_URL)
        class FakeResponse:
            def __init__(self, body):
                self.body = body
                self.read_size = None
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self, size=-1):
                self.read_size = size
                return self.body[:size]
        try:
            cloud.AI_API_KEY = "synthetic-provider-test-key"
            cloud.AI_MODEL = "bounded-response-test"
            cloud.AI_BASE_URL = "https://provider.example.test/v1"
            cloud.ANTHROPIC_BASE_URL = "https://anthropic.example.test"
            for provider in ("openai_compatible", "anthropic"):
                with self.subTest(provider=provider):
                    cloud.AI_PROVIDER = provider
                    body = (json.dumps({"choices": [{"message": {"content": "Bounded answer"}}]})
                            if provider == "openai_compatible" else
                            json.dumps({"content": [{"type": "text", "text": "Bounded answer"}]}))
                    response = FakeResponse(body.encode("utf-8"))
                    with patch.object(cloud, "urlopen", return_value=response):
                        answer, error = cloud.cloud_chat("Hello", {"facts": []})
                    self.assertEqual(answer, "Bounded answer")
                    self.assertIsNone(error)
                    self.assertEqual(response.read_size,
                                     cloud.MAX_CLOUD_PROVIDER_RESPONSE_BYTES + 1)
        finally:
            (cloud.AI_API_KEY, cloud.AI_PROVIDER, cloud.AI_MODEL,
             cloud.AI_BASE_URL, cloud.ANTHROPIC_BASE_URL) = old

    def test_direct_cloud_oversized_provider_response_is_rejected(self):
        from unittest.mock import patch

        old = (cloud.AI_API_KEY, cloud.AI_PROVIDER, cloud.AI_MODEL,
               cloud.AI_BASE_URL, cloud.ANTHROPIC_BASE_URL)
        class FakeResponse:
            def __init__(self):
                self.read_size = None
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self, size=-1):
                self.read_size = size
                return b"x" * size
        try:
            cloud.AI_API_KEY = "synthetic-provider-test-key"
            cloud.AI_MODEL = "bounded-response-test"
            cloud.AI_BASE_URL = "https://provider.example.test/v1"
            cloud.ANTHROPIC_BASE_URL = "https://anthropic.example.test"
            for provider in ("openai_compatible", "anthropic"):
                with self.subTest(provider=provider):
                    cloud.AI_PROVIDER = provider
                    response = FakeResponse()
                    with patch.object(cloud, "urlopen", return_value=response):
                        answer, error = cloud.cloud_chat("Hello", {"facts": []})
                    self.assertIsNone(answer)
                    self.assertEqual(error, "AI_PROVIDER_RESPONSE_TOO_LARGE")
                    self.assertEqual(response.read_size,
                                     cloud.MAX_CLOUD_PROVIDER_RESPONSE_BYTES + 1)
        finally:
            (cloud.AI_API_KEY, cloud.AI_PROVIDER, cloud.AI_MODEL,
             cloud.AI_BASE_URL, cloud.ANTHROPIC_BASE_URL) = old

    def test_provider_http_failure_logs_sanitized_diagnostics(self):
        old = (cloud.AI_API_KEY, cloud.AI_PROVIDER, cloud.AI_MODEL, cloud.AI_BASE_URL)
        try:
            cloud.AI_API_KEY = "secret-test-key-do-not-log"
            cloud.AI_PROVIDER = "openai_compatible"
            cloud.AI_MODEL = "test-model"
            cloud.AI_BASE_URL = "https://provider.example.test/v1"
            error = HTTPError(
                "https://provider.example.test/v1/chat/completions",
                503,
                "Service Unavailable",
                {"Retry-After": "12"},
                io.BytesIO(b'{"error":"private provider details"}'),
            )
            diagnostics = io.StringIO()
            with patch.object(cloud, "urlopen", side_effect=error):
                with contextlib.redirect_stderr(diagnostics):
                    answer, code = cloud.cloud_chat("Hello", {"facts": []})
            self.assertIsNone(answer)
            self.assertEqual(code, "AI_PROVIDER_HTTP_503")
            logged = diagnostics.getvalue()
            self.assertIn("http_status=503", logged)
            self.assertIn("retry_after=12", logged)
            self.assertIn("model=test-model", logged)
            self.assertNotIn("secret-test-key-do-not-log", logged)
            self.assertNotIn("private provider details", logged)
        finally:
            cloud.AI_API_KEY, cloud.AI_PROVIDER, cloud.AI_MODEL, cloud.AI_BASE_URL = old

    def test_health_is_public_and_does_not_reveal_key(self):
        status, _, data = self.request("/api/health")
        self.assertEqual(status, 200)
        self.assertTrue(data["auth_required"])
        self.assertNotIn("api_key", json.dumps(data).lower())
        self.assertNotIn("test-only-token", json.dumps(data))

    def test_homepage_serves_working_chat_interface(self):
        with urlopen(self.base + "/", timeout=3) as response:
            self.assertEqual(response.status, 200)
            self.assertIn("text/html", response.headers.get("Content-Type", ""))
            body = response.read().decode("utf-8")
        self.assertIn("Chat with JARVIS", body)
        self.assertIn("fetch('/api/chat'", body)
        self.assertIn("'Authorization':'Bearer '+token", body)
        self.assertNotIn("fetch('/api/public-chat'", body)

    def test_public_chat_reports_missing_provider_configuration(self):
        if cloud.AI_API_KEY:
            self.skipTest("AI provider is configured in this test environment")
        status, _, data = self.request("/api/public-chat", {"message": "Namaste"})
        self.assertEqual(status, 503)
        self.assertEqual(data["error"], "ai_not_configured")
        self.assertIn("not configured", data["message"])

    def test_public_chat_reaches_agent_without_private_token(self):
        old_key = cloud.AI_API_KEY
        old_enabled = cloud.PUBLIC_CHAT_ENABLED
        try:
            cloud.AI_API_KEY = "fake-test-provider-key"
            cloud.PUBLIC_CHAT_ENABLED = True
            with patch.object(cloud, "cloud_chat", return_value=("Namaste! Main JARVIS hoon.", None)) as mocked:
                status, _, data = self.request("/api/public-chat", {"message": "Namaste"})
            self.assertEqual(status, 200)
            self.assertEqual(data["answer"], "Namaste! Main JARVIS hoon.")
            mocked.assert_called_once()
            self.assertEqual(mocked.call_args.args[0], "Namaste")
        finally:
            cloud.AI_API_KEY = old_key
            cloud.PUBLIC_CHAT_ENABLED = old_enabled

    def test_public_chat_can_be_disabled(self):
        old_enabled = cloud.PUBLIC_CHAT_ENABLED
        try:
            cloud.PUBLIC_CHAT_ENABLED = False
            status, _, data = self.request("/api/public-chat", {"message": "Namaste"})
            self.assertEqual(status, 503)
            self.assertEqual(data["error"], "public_chat_disabled")
        finally:
            cloud.PUBLIC_CHAT_ENABLED = old_enabled

    def test_chat_requires_token(self):
        status, _, data = self.request("/api/chat", {"message": "calculate 2+2"})
        self.assertEqual(status, 401)
        self.assertEqual(data["error"], "unauthorized")

    def test_chat_accepts_token(self):
        status, _, data = self.request("/api/chat", {"message": "calculate 2+2"}, "test-only-token")
        self.assertEqual(status, 200)
        self.assertEqual(data["answer"], "2+2 = 4")

    def test_degraded_ai_response_returns_gateway_error(self):
        degraded = {"status": "degraded", "answer": "AI provider unavailable", "error": "CLOUD_AI_NOT_CONFIGURED"}
        old_key = cloud.AI_API_KEY
        try:
            cloud.AI_API_KEY = "fake-test-provider-key"
            with patch.object(cloud, "cloud_chat", return_value=(None, "CLOUD_AI_NOT_CONFIGURED")):
                status, _, data = self.request("/api/public-chat", {"message": "Explain gravity"})
            self.assertEqual(status, 502)
            self.assertEqual(data["status"], "degraded")
            self.assertEqual(data["error"], "CLOUD_AI_NOT_CONFIGURED")
        finally:
            cloud.AI_API_KEY = old_key

    def test_rejects_oversized_or_invalid_json(self):
        status, _, data = self.request("/api/chat", {"message": " " * 9000}, "test-only-token")
        self.assertEqual(status, 400)
        self.assertEqual(data["error"], "message_required_or_too_long")

    def test_options_preflight_returns_empty_204_body(self):
        req = Request(self.base + "/api/chat", headers={
            "Origin": "https://addin.example.test",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        }, method="OPTIONS")
        with urlopen(req, timeout=3) as response:
            self.assertEqual(response.status, 204)
            self.assertEqual(response.read(), b"")
            self.assertEqual(response.headers.get("Content-Length"), "0")
            self.assertEqual(response.headers.get("Access-Control-Allow-Origin"), "https://addin.example.test")

    def test_static_taskpane_is_served_without_auth(self):
        with urlopen(self.base + "/excel/taskpane.html", timeout=3) as response:
            self.assertEqual(response.status, 200)
            self.assertIn("text/html", response.headers.get("Content-Type", ""))
            body = response.read().decode("utf-8")
        self.assertIn("JARVIS", body)

    def test_cors_reflects_only_allowlisted_origin(self):
        status, headers, _ = self.request("/api/health", origin="https://addin.example.test")
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("Access-Control-Allow-Origin"), "https://addin.example.test")
        _, headers, _ = self.request("/api/health", origin="https://evil.example.test")
        self.assertIsNone(headers.get("Access-Control-Allow-Origin"))

    def test_freellmapi_counts_as_configured_only_when_allowed_by_free_only_policy(self):
        old_provider = cloud.AI_PROVIDER
        try:
            cloud.AI_PROVIDER = "hybrid"
            with patch.dict(os.environ, {
                "JARVIS_AI_FREE_ONLY": "true",
                "FREELLMAPI_API_KEY": "unified-test-key",
            }, clear=True):
                self.assertFalse(cloud.ai_is_configured())
            with patch.dict(os.environ, {
                "JARVIS_AI_FREE_ONLY": "true",
                "JARVIS_FREELLMAPI_FREE_ONLY_CONFIRMED": "true",
                "FREELLMAPI_API_KEY": "unified-test-key",
            }, clear=True):
                self.assertTrue(cloud.ai_is_configured())
        finally:
            cloud.AI_PROVIDER = old_provider

if __name__ == "__main__":
    unittest.main()
