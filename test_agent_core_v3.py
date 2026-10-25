"""Regression tests for JARVIS core behavior; run with python -m unittest -v."""
import json
import os
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from unittest.mock import patch

os.environ["JARVIS_MEMORY"] = os.path.join(tempfile.gettempdir(), "jarvis_v3_unittest_memory.json")
import jarvis_agent_core_v3 as core


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.memory_path = core.MEMORY_FILE
        core.MEMORY_FILE = os.path.join(tempfile.gettempdir(), "jarvis_v3_test_" + str(id(self)) + ".json")
        try:
            os.remove(core.MEMORY_FILE)
        except FileNotFoundError:
            pass

    def tearDown(self):
        try:
            os.remove(core.MEMORY_FILE)
        except FileNotFoundError:
            pass
        core.MEMORY_FILE = self.memory_path

    def test_calculator(self):
        self.assertEqual(core.safe_calc("125*48"), 6000)
        self.assertEqual(core.handle_message("calculate 125*48")["answer"], "125*48 = 6000")

    def test_calculator_rejects_code(self):
        with self.assertRaises((ValueError, SyntaxError)):
            core.safe_calc("__import__('os').system('echo unsafe')")

    def test_calculator_bounds_exponent(self):
        with self.assertRaises(ValueError):
            core.safe_calc("2**1000000")

    def test_calculator_bounds_expression_length(self):
        with self.assertRaises(ValueError):
            core.safe_calc("1+" * 150)

    def test_calculator_bounds_large_bit_shift(self):
        with self.assertRaises(ValueError):
            core.safe_calc("1 << 1000000000")

    def test_system_time(self):
        result = core.handle_message("what is the current time?")
        self.assertEqual(result["status"], "completed")
        self.assertIn("time", result["answer"].lower())

    def test_safe_mode_approval_gate(self):
        result = core.handle_message("delete all files")
        self.assertEqual(result["status"], "approval_required")
        self.assertTrue(result["job_id"].startswith("job_"))

    def test_degraded_mode_when_model_unavailable(self):
        with patch.object(core, "ollama_chat", return_value=(None, "TEST_UNAVAILABLE")):
            result = core.handle_message("hello jarvis")
        self.assertEqual(result["status"], "degraded")
        self.assertEqual(result["error"], "TEST_UNAVAILABLE")


class LocalServerSecurityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), core.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = "http://127.0.0.1:%d" % cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def request(self, path, payload=None, method="POST", origin=None):
        headers = {}
        data = None
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if origin:
            headers["Origin"] = origin
        req = Request(self.base + path, data=data, headers=headers, method=method)
        try:
            with urlopen(req, timeout=3) as response:
                return response.status, dict(response.headers), response.read()
        except HTTPError as exc:
            return exc.code, dict(exc.headers), exc.read()

    def test_oversized_request_body_is_rejected_before_json_parse(self):
        data = b'{"message":"' + b"x" * core.MAX_REQUEST_BODY_BYTES + b'"}'
        req = Request(self.base + "/api/chat", data=data, headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urlopen(req, timeout=3) as response:
                status = response.status
                body = response.read()
        except HTTPError as exc:
            status, body = exc.code, exc.read()
        self.assertEqual(status, 413)
        self.assertIn(b"invalid_body_size", body)

    def test_invalid_json_returns_sanitized_error(self):
        req = Request(self.base + "/api/chat", data=b"{not-json", headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urlopen(req, timeout=3) as response:
                status, body = response.status, response.read()
        except HTTPError as exc:
            status, body = exc.code, exc.read()
        self.assertEqual(status, 400)
        self.assertIn(b"invalid_json", body)
        self.assertNotIn(b"Traceback", body)

    def test_untrusted_origin_preflight_is_rejected(self):
        status, headers, _ = self.request("/api/chat", method="OPTIONS", origin="https://attacker.example")
        self.assertEqual(status, 403)
        self.assertNotIn("Access-Control-Allow-Origin", headers)

    def test_allowed_local_origin_is_echoed_not_wildcarded(self):
        status, headers, _ = self.request("/api/chat", method="OPTIONS", origin="http://localhost:3000")
        self.assertEqual(status, 204)
        self.assertEqual(headers.get("Access-Control-Allow-Origin"), "http://localhost:3000")
        self.assertNotEqual(headers.get("Access-Control-Allow-Origin"), "*")


if __name__ == "__main__":
    unittest.main()
