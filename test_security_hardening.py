"""Regression tests for the security hardening branch.

Categories: UNIT (pure functions) and LOOPBACK (real HTTP to a throw-away 127.0.0.1 server).
No live cloud service and no real AI provider is contacted.
"""
import io
import json
import os
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

os.environ.setdefault("JARVIS_MEMORY", os.path.join(tempfile.gettempdir(), "jarvis_hardening_test_memory.json"))
import jarvis_agent_core_v3 as core
import jarvis_cloud as cloud


class SharedRateLimit(unittest.TestCase):
    def setUp(self):
        self.old = (cloud.RATE_LIMIT_REDIS_URL, cloud.RATE_LIMIT_REDIS_TOKEN)
        cloud.RATE_LIMIT_REDIS_URL = "https://redis.example.test"
        cloud.RATE_LIMIT_REDIS_TOKEN = "test-token-never-real"

    def tearDown(self):
        cloud.RATE_LIMIT_REDIS_URL, cloud.RATE_LIMIT_REDIS_TOKEN = self.old

    def test_shared_limiter_uses_atomic_redis_sliding_window(self):
        with patch.object(cloud, "urlopen", return_value=io.BytesIO(b'{"result":1}')) as mocked:
            self.assertTrue(cloud._distributed_rate_limit("authenticated", "203.0.113.8", 4, 60))
        request = mocked.call_args.args[0]
        command = json.loads(request.data.decode("utf-8"))
        self.assertEqual(command[0:3], ["EVAL", cloud._RATE_LIMIT_LUA, "1"])
        self.assertIn("ZREMRANGEBYSCORE", command[1])
        self.assertNotIn("203.0.113.8", command[3])
        self.assertEqual(request.get_header("Authorization"), "Bearer test-token-never-real")

    def test_shared_limiter_returns_denied_when_quota_is_full(self):
        with patch.object(cloud, "urlopen", return_value=io.BytesIO(b'{"result":0}')):
            self.assertFalse(cloud._distributed_rate_limit("public", "203.0.113.8", 2, 60))

    def test_shared_redis_url_rejects_unsafe_or_malformed_destinations(self):
        unsafe_urls = (
            "http://redis.example.test",
            "https://user:password@redis.example.test",
            "https://redis.example.test?token=secret",
            "https://redis.example.test#fragment",
            "https://redis.example.test:invalid",
            "https://redis.example.test:70000",
            "https://",
        )
        for url in unsafe_urls:
            with self.subTest(url=url):
                cloud.RATE_LIMIT_REDIS_URL = url
                with patch.object(cloud, "urlopen") as mocked:
                    with self.assertRaises(cloud.RateLimitBackendUnavailable):
                        cloud._distributed_rate_limit("public", "203.0.113.8", 2, 60)
                    mocked.assert_not_called()

    def test_partial_configuration_fails_closed(self):
        cloud.RATE_LIMIT_REDIS_TOKEN = ""
        with self.assertRaises(cloud.RateLimitBackendUnavailable):
            cloud._distributed_rate_limit("public", "203.0.113.8", 2, 60)

    def test_redis_failure_fails_closed(self):
        with patch.object(cloud, "urlopen", side_effect=OSError("offline")):
            with self.assertRaises(cloud.RateLimitBackendUnavailable):
                cloud._distributed_rate_limit("public", "203.0.113.8", 2, 60)


class CalculatorResourceLimits(unittest.TestCase):
    def test_nested_power_tower_is_rejected_fast(self):
        # Regression: this exact shape hung the deployed public chat (each exponent <= 100, but nested).
        for expr in ["((((((9**100)**100)**100)**100)**100)**100)**100", "9**9**9**9", "(9**100)**100"]:
            start = time.time()
            with self.assertRaises(ValueError, msg=expr):
                core.safe_calc(expr)
            self.assertLess(time.time() - start, 1.0, expr)

    def test_other_bombs_and_valid_math(self):
        for bad in ["1<<100000", "(1<<1000)*(1<<1000)*(1<<1000)*(1<<1000)*(1<<1000)", "1/0", "True+1", '"a"*9', "9" * 250,
                    "(" * 300 + "1" + ")" * 300]:
            with self.assertRaises(ValueError, msg=bad[:30]):
                core.safe_calc(bad)
        self.assertEqual(core.safe_calc("125*48"), 6000)
        self.assertEqual(core.safe_calc("2**10"), 1024)
        self.assertEqual(core.safe_calc("-(3+4)*2"), -14)
        self.assertAlmostEqual(core.safe_calc("10/4"), 2.5)


class SafeModeHeuristic(unittest.TestCase):
    def test_actions_need_approval(self):
        for m in ["delete all files", "please email my boss the report", "send money to Rahul", "purani files mita do",
                  "install this app", "shutdown the computer"]:
            self.assertTrue(core.is_high_impact(m), m)

    def test_questions_are_not_blocked(self):
        for m in ["What is a message queue?", "pay attention in class", "how to delete a git branch?",
                  "explain what a post request is", "kya hota hai email", "hello jarvis", "best resume format"]:
            self.assertFalse(core.is_high_impact(m), m)


class MemoryAndJobs(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".json")
        os.close(fd)
        os.unlink(self.path)
        self.old = core.MEMORY_FILE
        core.MEMORY_FILE = self.path

    def tearDown(self):
        core.MEMORY_FILE = self.old
        if os.path.exists(self.path):
            os.unlink(self.path)

    def test_remember_false_writes_nothing(self):
        core.handle_message("calculate 2+2", remember=False)
        self.assertFalse(os.path.exists(self.path))
        core.handle_message("calculate 2+2")
        self.assertTrue(os.path.exists(self.path))

    def test_concurrent_writes_do_not_lose_history(self):
        errors = []

        def work(i):
            try:
                core.handle_message(f"calculate {i}+1")
            except Exception as exc:  # pragma: no cover
                errors.append(exc)
        threads = [threading.Thread(target=work, args=(i,)) for i in range(30)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertEqual(errors, [])
        with open(self.path, encoding="utf-8") as f:
            self.assertEqual(len(json.load(f)["history"]), 30)

    def test_job_table_is_bounded(self):
        for _ in range(core.MAX_JOBS + 20):
            core.new_job()
        self.assertLessEqual(len(core._jobs), core.MAX_JOBS)

    def test_oversized_message_rejected(self):
        self.assertEqual(core.handle_message("a" * (core.MAX_MESSAGE_CHARS + 1))["error"], "message_too_long")


class GatewayHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.saved = (cloud.API_TOKEN, cloud.AI_API_KEY, cloud.PUBLIC_CHAT_ENABLED, cloud.PUBLIC_CHAT_LIMIT,
                     cloud.TRUSTED_PROXY_HOPS, cloud.API_RATE_LIMIT, core.MEMORY_FILE, cloud.AI_PROVIDER)
        cloud.API_TOKEN, cloud.AI_API_KEY, cloud.PUBLIC_CHAT_ENABLED = "hardening-test-token-123456", "test-ai-key-not-real-123456", True
        cloud.AI_PROVIDER = "openai_compatible"
        fd, cls.mem = tempfile.mkstemp(suffix=".json")
        os.close(fd)
        os.unlink(cls.mem)
        core.MEMORY_FILE = cls.mem
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), cloud.Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = "http://127.0.0.1:%s" % cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        (cloud.API_TOKEN, cloud.AI_API_KEY, cloud.PUBLIC_CHAT_ENABLED, cloud.PUBLIC_CHAT_LIMIT,
         cloud.TRUSTED_PROXY_HOPS, cloud.API_RATE_LIMIT, core.MEMORY_FILE, cloud.AI_PROVIDER) = cls.saved
        if os.path.exists(cls.mem):
            os.unlink(cls.mem)

    def test_public_chat_default_is_disabled(self):
        self.assertFalse(self.saved[2], "public unauthenticated chat must default to disabled")

    def test_web_chat_uses_authenticated_api_not_public_chat(self):
        html = cloud.WEB_INDEX.read_text(encoding="utf-8")
        self.assertIn("fetch('/api/chat'", html)
        self.assertIn("'Authorization':'Bearer '+token", html)
        self.assertNotIn("fetch('/api/public-chat'", html)

    def setUp(self):
        cloud._PUBLIC_CHAT_HITS.clear()
        cloud._API_HITS.clear()
        cloud.API_RATE_LIMIT = 120
        if os.path.exists(self.mem):
            os.unlink(self.mem)
        cloud.PUBLIC_CHAT_LIMIT = 3
        cloud.TRUSTED_PROXY_HOPS = 0

    def post(self, path, payload, headers=None):
        h = {"Content-Type": "application/json", **(headers or {})}
        try:
            with urlopen(Request(self.base + path, data=json.dumps(payload).encode(), headers=h, method="POST"), timeout=5) as r:
                return r.status, json.loads(r.read()), dict(r.headers)
        except HTTPError as exc:
            return exc.code, json.loads(exc.read()), dict(exc.headers)

    def test_public_chat_bomb_returns_quickly_and_is_not_persisted(self):
        start = time.time()
        code, data, _ = self.post("/api/public-chat", {"message": "calculate ((((((9**100)**100)**100)**100)**100)**100)**100"})
        self.assertLess(time.time() - start, 2.0)
        self.assertEqual(data["error"], "invalid_calculation")
        code, data, _ = self.post("/api/public-chat", {"message": "calculate 2+2"})
        self.assertEqual(data["answer"], "2+2 = 4")
        self.assertFalse(os.path.exists(self.mem), "anonymous public chat must not write to shared memory")

    def test_authenticated_chat_still_remembers(self):
        code, data, _ = self.post("/api/chat", {"message": "calculate 3+3"}, {"Authorization": "Bearer " + cloud.API_TOKEN})
        self.assertEqual((code, data["answer"]), (200, "3+3 = 6"))
        self.assertTrue(os.path.exists(self.mem))

    def test_authenticated_api_is_rate_limited_per_client(self):
        cloud.API_RATE_LIMIT = 2
        headers = {"Authorization": "Bearer " + cloud.API_TOKEN}
        payload = {"message": "calculate 1+1"}
        self.assertEqual(self.post("/api/chat", payload, headers)[0], 200)
        self.assertEqual(self.post("/api/chat", payload, headers)[0], 200)
        self.assertEqual(self.post("/api/chat", payload, headers)[0], 429)

    def test_non_ascii_authorization_header_is_401_not_a_dropped_connection(self):
        code, data, _ = self.post("/api/chat", {"message": "hi"}, {"Authorization": "Bearer tést".encode("utf-8").decode("latin-1")})
        self.assertEqual((code, data["error"]), (401, "unauthorized"))

    def test_rate_limit_is_per_client_behind_a_trusted_proxy(self):
        cloud.TRUSTED_PROXY_HOPS = 1
        msg = {"message": "calculate 1+1"}
        for _ in range(3):
            self.assertEqual(self.post("/api/public-chat", msg, {"X-Forwarded-For": "203.0.113.10"})[0], 200)
        self.assertEqual(self.post("/api/public-chat", msg, {"X-Forwarded-For": "203.0.113.10"})[0], 429)
        # A different real client is unaffected, and spoofed left-hand entries cannot dodge or hit someone else's bucket.
        self.assertEqual(self.post("/api/public-chat", msg, {"X-Forwarded-For": "203.0.113.99"})[0], 200)
        self.assertEqual(self.post("/api/public-chat", msg, {"X-Forwarded-For": "1.2.3.4, 203.0.113.10"})[0], 429)

    def test_without_trusted_proxy_forwarded_header_is_ignored(self):
        msg = {"message": "calculate 1+1"}
        for i in range(3):
            self.post("/api/public-chat", msg, {"X-Forwarded-For": "198.51.100.%d" % i})
        self.assertEqual(self.post("/api/public-chat", msg, {"X-Forwarded-For": "198.51.100.77"})[0], 429)

    def test_security_headers_and_request_id(self):
        _, _, h = self.post("/api/public-chat", {"message": "calculate 1+1"}, {"X-Request-ID": "client-req-12345"})
        self.assertEqual(h.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(h.get("X-Frame-Options"), "DENY")
        self.assertEqual(h.get("Referrer-Policy"), "no-referrer")
        self.assertIn("default-src 'self'", h.get("Content-Security-Policy", ""))
        self.assertIn("object-src 'none'", h.get("Content-Security-Policy", ""))
        self.assertIn("frame-ancestors 'none'", h.get("Content-Security-Policy", ""))
        self.assertEqual(h.get("X-Request-ID"), "client-req-12345")
        _, _, h2 = self.post("/api/public-chat", {"message": "calculate 1+1"}, {"X-Request-ID": "bad id!"})
        self.assertNotEqual(h2.get("X-Request-ID"), "bad id!")

    def test_redaction(self):
        old = cloud.AI_API_KEY
        cloud.AI_API_KEY = "sk-test-key-value-123456"
        try:
            out = cloud.redact("fail key=sk-test-key-value-123456 Bearer abcdefghijklmnop1234 AIzaSyABCDEFGHIJKLMNOPQRSTUV")
        finally:
            cloud.AI_API_KEY = old
        for secret in ("sk-test-key-value-123456", "abcdefghijklmnop1234", "AIzaSyABCDEFGHIJKLMNOPQRSTUV"):
            self.assertNotIn(secret, out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
