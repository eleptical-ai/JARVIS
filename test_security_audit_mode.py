import json
import unittest
from unittest.mock import patch

import jarvis_agent_core_v3 as core
import jarvis_cloud
from jarvis_security_audit_mode import AUDIT_CHECKS, AUDIT_SYSTEM_PROMPT, HUMAN_CHECKS, is_security_audit_request, prepare_security_audit_message

class SecurityAuditModeTests(unittest.TestCase):
    def test_explicit_start_phrases_enable_mode(self):
        for message in ("Start the audit", "START SECURITY AUDIT", "Security Audit Mode"):
            with self.subTest(message=message):
                self.assertTrue(is_security_audit_request(message))

    def test_prefix_enables_mode_and_preserves_request(self):
        message = "/security-audit Check the Python API routes"
        self.assertTrue(is_security_audit_request(message))
        self.assertEqual(prepare_security_audit_message(message), "Check the Python API routes")

    def test_security_prefix_is_case_insensitive(self):
        self.assertTrue(is_security_audit_request("SECURITY AUDIT: inspect auth"))
        self.assertEqual(prepare_security_audit_message("SECURITY AUDIT: inspect auth"), "inspect auth")

    def test_ordinary_security_question_does_not_enable_mode(self):
        self.assertFalse(is_security_audit_request("How does rate limiting work?"))
        self.assertFalse(is_security_audit_request("Please explain API security."))

    def test_local_core_uses_audit_prompt_without_personal_memory(self):
        class FakeResponse:
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self):
                return b'{"response":"Audit mode ready"}'

        with patch.object(core, "urlopen", return_value=FakeResponse()) as mocked:
            answer, error = core.local_ollama_chat("Start the audit", {"facts": ["private-memory-marker"]})
        self.assertEqual((answer, error), ("Audit mode ready", None))
        payload = json.loads(mocked.call_args.args[0].data.decode("utf-8"))
        self.assertIn("CODE CHECK INVENTORY", payload["prompt"])
        self.assertNotIn("private-memory-marker", payload["prompt"])

    def test_checklist_matches_uploaded_guide_counts(self):
        self.assertEqual(len(AUDIT_CHECKS), 67)
        self.assertEqual(len(HUMAN_CHECKS), 18)
        self.assertIn("13.7", AUDIT_SYSTEM_PROMPT)
        self.assertIn("H18", AUDIT_SYSTEM_PROMPT)

    def test_prompt_preserves_approval_and_evidence_boundaries(self):
        self.assertIn("Read-only by default", AUDIT_SYSTEM_PROMPT)
        self.assertIn("CAN'T VERIFY", AUDIT_SYSTEM_PROMPT)
        self.assertIn("Do not claim an app is", AUDIT_SYSTEM_PROMPT)
        self.assertIn("Do not provision paid services", AUDIT_SYSTEM_PROMPT)


    def test_normal_cloud_chat_prompt_uses_real_line_breaks(self):
        captured = {}

        def route_chat(message, system_prompt):
            captured["prompt"] = system_prompt
            return "ok", None, "test-provider"

        with patch.object(jarvis_cloud, "AI_PROVIDER", "hybrid"), \
             patch.object(jarvis_cloud, "ai_is_configured", return_value=True), \
             patch.object(jarvis_cloud.multi_model_router, "route_chat", side_effect=route_chat):
            answer, error = jarvis_cloud.cloud_chat("hello", {"facts": []})

        self.assertEqual((answer, error), ("ok", None))
        self.assertIn("high-impact actions.\n\nRelevant user memory facts:", captured["prompt"])
        self.assertNotIn(r"high-impact actions.\n\nRelevant user memory facts:", captured["prompt"])

if __name__ == "__main__":
    unittest.main()
