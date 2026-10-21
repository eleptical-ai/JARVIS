"""HTTP smoke tests for the JARVIS cloud gateway using an ephemeral localhost port."""
from __future__ import annotations

import base64
import http.client
import json
import threading
import unittest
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


if __name__ == "__main__":
    unittest.main()
