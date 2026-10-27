import json
import unittest
from unittest.mock import patch
import jarvis_personal_model as pm

class _Response:
    def __init__(self, payload): self.payload = payload
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def read(self): return json.dumps(self.payload).encode("utf-8")

class PersonalModelTests(unittest.TestCase):
    def test_persona_contains_bounded_context(self):
        prompt = pm.build_system_prompt("JARVIS custom", ["fact one", "fact two"])
        self.assertIn("JARVIS custom", prompt)
        self.assertIn("fact one", prompt)
        self.assertIn("fact two", prompt)

    def test_context_limits_to_last_items(self):
        prompt = pm.build_system_prompt("persona", [str(i) for i in range(20)])
        self.assertIn("- 19", prompt)
        self.assertNotIn("- 0\n", prompt)

    def test_chat_uses_local_ollama(self):
        response = _Response({"message": {"content": "Namaste!"}})
        with patch.object(pm, "urlopen", return_value=response) as mocked:
            result = pm.chat("Hello", model="test:1b", base_url="http://127.0.0.1:11434")
        self.assertEqual(result["answer"], "Namaste!")
        self.assertTrue(result["local_only"])
        req = mocked.call_args.args[0]
        self.assertTrue(req.full_url.endswith("/api/chat"))
        body = json.loads(req.data.decode("utf-8"))
        self.assertEqual(body["model"], "test:1b")
        self.assertEqual(body["messages"][1]["content"], "Hello")

    def test_rejects_empty_message(self):
        with self.assertRaises(ValueError): pm.chat("  ")

    def test_rejects_untrusted_plain_http_endpoint(self):
        with self.assertRaises(ValueError): pm.chat("hi", base_url="http://192.168.1.8:11434")

    def test_normalizes_openai_compatible_url(self):
        response = _Response({"message": {"content": "ok"}})
        with patch.object(pm, "urlopen", return_value=response) as mocked:
            pm.chat("hello", base_url="http://localhost:11434/v1")
        self.assertTrue(mocked.call_args.args[0].full_url.endswith("/api/chat"))

if __name__ == "__main__": unittest.main()
