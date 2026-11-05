"""HTTP smoke tests for the JARVIS cloud gateway using an ephemeral localhost port."""
from __future__ import annotations

import base64
import http.client
import json
import os
import threading
import unittest
from unittest.mock import patch
from http.server import ThreadingHTTPServer

import jarvis_cloud


class CloudApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original_token = jarvis_cloud.API_TOKEN
        jarvis_cloud.API_TOKEN = "test-token-only"
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), jarvis_cloud.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.port = cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)
        jarvis_cloud.API_TOKEN = cls.original_token

    def request(self, method, path, body=None, token=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
        headers = {}
        encoded = None
        if body is not None:
            encoded = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if token is not None:
            headers["Authorization"] = "Bearer " + token
        conn.request(method, path, body=encoded, headers=headers)
        response = conn.getresponse()
        raw = response.read()
        status = response.status
        conn.close()
        data = json.loads(raw.decode("utf-8")) if raw else {}
        return status, data

    def test_health_endpoint(self):
        status, data = self.request("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(data["service"], "JARVIS Cloud Gateway")
        self.assertTrue(data["auth_required"])

    def test_health_reports_local_inference_disabled_without_claiming_inference(self):
        with patch.dict(os.environ, {"JARVIS_OLLAMA_ENABLED": "false"}):
            status, data = self.request("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(data["local_inference"]["reason"], "disabled")
        self.assertFalse(data["local_inference"]["inference_tested"])

    def test_health_reports_enabled_local_engine_status(self):
        expected = {"ok": True, "engine": "ollama", "models": ["qwen2.5:3b"],
                    "model_count": 1, "inference_tested": False}
        with patch.dict(os.environ, {"JARVIS_OLLAMA_ENABLED": "true"}), \
             patch.object(jarvis_cloud.local_model_router, "health_check", return_value=expected) as mocked:
            status, data = self.request("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertTrue(data["local_inference"]["enabled"])
        self.assertTrue(data["local_inference"]["ok"])
        self.assertFalse(data["local_inference"]["inference_tested"])
        mocked.assert_called_once_with(timeout=2)

    def test_health_endpoint_accepts_post_without_processing_body(self):
        status, data = self.request("POST", "/api/health", {"ignored": True})
        self.assertEqual(status, 200)
        self.assertEqual(data["service"], "JARVIS Cloud Gateway")

    def test_tool_catalog_requires_token(self):
        status, _ = self.request("GET", "/api/tools")
        self.assertEqual(status, 401)
        status, data = self.request("GET", "/api/tools", token="test-token-only")
        self.assertEqual(status, 200)
        self.assertIn("calculator", {item["name"] for item in data["tools"]})

    def test_tool_catalog_rejects_wrong_token(self):
        status, data = self.request("GET", "/api/tools", token="wrong-token")
        self.assertEqual(status, 401)
        self.assertEqual(data["error"], "unauthorized")

    def test_protected_endpoint_returns_503_when_server_token_unconfigured(self):
        original = jarvis_cloud.API_TOKEN
        try:
            jarvis_cloud.API_TOKEN = ""
            status, data = self.request("GET", "/api/tools")
            self.assertEqual(status, 503)
            self.assertEqual(data["error"], "server_not_configured")
        finally:
            jarvis_cloud.API_TOKEN = original

    def test_invalid_json_returns_client_error_without_traceback(self):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
        conn.request(
            "POST", "/api/tools/run", body=b"{not-json",
            headers={"Authorization": "Bearer test-token-only", "Content-Type": "application/json"},
        )
        response = conn.getresponse()
        raw = response.read()
        status = response.status
        conn.close()
        self.assertEqual(status, 400)
        self.assertEqual(json.loads(raw.decode("utf-8"))["error"], "invalid_json")

    def test_cors_allows_only_configured_origin(self):
        original = set(jarvis_cloud.ALLOWED_ORIGINS)
        try:
            jarvis_cloud.ALLOWED_ORIGINS = {"https://jarvis.example"}
            def request_origin(origin):
                conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
                conn.request("GET", "/api/health", headers={"Origin": origin})
                response = conn.getresponse()
                headers = dict(response.getheaders())
                response.read()
                conn.close()
                return response.status, headers
            status, allowed_headers = request_origin("https://jarvis.example")
            self.assertEqual(status, 200)
            self.assertEqual(allowed_headers.get("Access-Control-Allow-Origin"), "https://jarvis.example")
            status, blocked_headers = request_origin("https://evil.example")
            self.assertEqual(status, 200)
            self.assertNotIn("Access-Control-Allow-Origin", blocked_headers)
        finally:
            jarvis_cloud.ALLOWED_ORIGINS = original


    def test_council_endpoint_requires_token(self):
        status, data = self.request(
            "POST", "/api/council",
            {"message": "Review this plan", "max_models": 2},
        )
        self.assertEqual(status, 401)
        self.assertEqual(data["error"], "unauthorized")

    def test_council_endpoint_returns_model_opinions(self):
        expected = {
            "status": "completed",
            "mode": "independent_model_opinions",
            "opinions": [
                {"provider": "groq", "model": "test-free-model", "answer": "Option A is simpler."},
                {"provider": "ollama", "model": "local-test-model", "answer": "Add a rollback plan."},
            ],
            "failures": [],
            "responding_models": 2,
            "requested_models": 2,
            "paid_providers_allowed": False,
            "note": "Test fixture",
        }
        with patch.object(jarvis_cloud.ai_council, "run_council", return_value=expected) as mocked:
            status, data = self.request(
                "POST", "/api/council",
                {"message": "Review this plan", "max_models": 2},
                token="test-token-only",
            )
        self.assertEqual(status, 200)
        self.assertEqual(data["mode"], "independent_model_opinions")
        self.assertEqual(data["responding_models"], 2)
        self.assertEqual([item["provider"] for item in data["opinions"]], ["groq", "ollama"])
        mocked.assert_called_once()

    def test_calculator_tool_endpoint(self):
        status, data = self.request(
            "POST", "/api/tools/run",
            {"tool": "calculator", "arguments": {"expression": "6 * 7"}},
            token="test-token-only",
        )
        self.assertEqual(status, 200)
        self.assertEqual(data["result"]["result"], 42)

    def test_unknown_tool_is_not_executed(self):
        status, data = self.request(
            "POST", "/api/tools/run",
            {"tool": "shell", "arguments": {"command": "echo unsafe"}},
            token="test-token-only",
        )
        self.assertEqual(status, 404)
        self.assertEqual(data["error"], "tool_not_found")

    def test_document_text_extraction_endpoint(self):
        payload = base64.b64encode(b"Cloud API smoke test").decode("ascii")
        status, data = self.request(
            "POST", "/api/documents/extract",
            {"filename": "smoke.txt", "content_base64": payload},
            token="test-token-only",
        )
        self.assertEqual(status, 200)
        self.assertEqual(data["result"]["text"], "Cloud API smoke test")

    def test_document_upload_body_limit(self):
        # Content-Length is rejected before JSON parsing or document processing.
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
        # Advertise an oversized body without sending it. The handler must
        # reject from Content-Length alone, before trying to read request bytes.
        conn.putrequest("POST", "/api/documents/extract")
        conn.putheader("Content-Length", "1500001")
        conn.putheader("Authorization", "Bearer test-token-only")
        conn.putheader("Content-Type", "application/json")
        conn.endheaders()
        response = conn.getresponse()
        raw = response.read()
        conn.close()
        self.assertEqual(response.status, 413)
        self.assertEqual(json.loads(raw.decode("utf-8"))["error"], "invalid_body_size")


    def test_reverse_engineering_tool_endpoint_is_static_only(self):
        payload = base64.b64encode(b"MZ sample powershell string").decode("ascii")
        status, data = self.request(
            "POST", "/api/tools/run",
            {"tool": "reverse_engineering", "arguments": {
                "filename": "sample.exe", "content_base64": payload
            }},
            token="test-token-only",
        )
        self.assertEqual(status, 200)
        result = data["result"]
        self.assertEqual(result["analysis_mode"], "static_only")
        self.assertFalse(result["executed"])
        self.assertEqual(result["file_type"], "PE/DOS executable (MZ header; PE signature not fully validated)")
        self.assertTrue(result["sha256"])

    def test_reverse_engagement_tool_endpoint_never_publishes(self):
        status, data = self.request(
            "POST", "/api/tools/run",
            {"tool": "reverse_engagement", "arguments": {
                "post_text": "We shipped a new open-source release.",
                "goal": "ask_question",
                "tone": "professional",
                "platform": "example"
            }},
            token="test-token-only",
        )
        self.assertEqual(status, 200)
        result = data["result"]
        self.assertEqual(result["mode"], "suggestion_only")
        self.assertFalse(result["sent"])
        self.assertTrue(result["requires_user_review"])
        self.assertTrue(result["draft_replies"])

    def test_reverse_engagement_rejects_invalid_goal_at_api_boundary(self):
        status, data = self.request(
            "POST", "/api/tools/run",
            {"tool": "reverse_engagement", "arguments": {
                "post_text": "A public post", "goal": "spam-everyone"
            }},
            token="test-token-only",
        )
        self.assertEqual(status, 400)
        self.assertEqual(data["error"], "invalid_tool_arguments")


    def test_device_management_requires_owner_token(self):
        status, data = self.request("GET", "/api/devices")
        self.assertEqual(status, 401)
        self.assertEqual(data["error"], "unauthorized")
        status, data = self.request(
            "POST", "/api/devices/pairing-code",
            {"requested_capabilities": ["app_launch"], "approved_capabilities": ["app_launch"]},
        )
        self.assertEqual(status, 401)

    def test_owner_approved_device_pairing_list_and_revoke(self):
        original = jarvis_cloud.DEVICE_REGISTRY
        jarvis_cloud.DEVICE_REGISTRY = jarvis_cloud.device_pairing.DevicePairingRegistry()
        try:
            status, issued = self.request(
                "POST", "/api/devices/pairing-code",
                {"requested_capabilities": ["app_launch", "clipboard_read"],
                 "approved_capabilities": ["app_launch"]},
                token="test-token-only",
            )
            self.assertEqual(status, 201)
            self.assertEqual(issued["requested_capabilities"], ["app_launch", "clipboard_read"])

            # Pair exchange is the only unauthenticated device endpoint; the one-use
            # short-lived code is the proof, and capabilities stay owner-approved.
            status, paired = self.request(
                "POST", "/api/devices/pair",
                {"code": issued["code"], "name": "Test Android", "platform": "android"},
            )
            self.assertEqual(status, 201)
            self.assertEqual(paired["capabilities"], ["app_launch"])
            self.assertTrue(paired["credential"])

            status, listing = self.request("GET", "/api/devices", token="test-token-only")
            self.assertEqual(status, 200)
            self.assertEqual(len(listing["devices"]), 1)
            self.assertNotIn("credential", listing["devices"][0])
            self.assertNotIn("credential_hash", listing["devices"][0])

            status, revoked = self.request(
                "POST", "/api/devices/revoke", {"device_id": paired["device_id"]},
                token="test-token-only",
            )
            self.assertEqual(status, 200)
            self.assertTrue(revoked["device"]["revoked"])
            self.assertEqual(revoked["device"]["capabilities"], [])
        finally:
            jarvis_cloud.DEVICE_REGISTRY = original

    def test_device_pairing_rejects_reuse_and_client_cannot_self_grant(self):
        original = jarvis_cloud.DEVICE_REGISTRY
        jarvis_cloud.DEVICE_REGISTRY = jarvis_cloud.device_pairing.DevicePairingRegistry()
        try:
            status, issued = self.request(
                "POST", "/api/devices/pairing-code",
                {"requested_capabilities": ["app_launch", "clipboard_read"],
                 "approved_capabilities": ["app_launch"]},
                token="test-token-only",
            )
            self.assertEqual(status, 201)
            status, paired = self.request(
                "POST", "/api/devices/pair",
                {"code": issued["code"], "name": "Laptop", "platform": "windows",
                 "capabilities": ["clipboard_read"]},
            )
            self.assertEqual(status, 201)
            self.assertEqual(paired["capabilities"], ["app_launch"])
            status, reused = self.request(
                "POST", "/api/devices/pair",
                {"code": issued["code"], "name": "Second", "platform": "windows"},
            )
            self.assertEqual(status, 400)
            self.assertIn("expired_or_invalid", reused["error"])
        finally:
            jarvis_cloud.DEVICE_REGISTRY = original


if __name__ == "__main__":
    unittest.main()
