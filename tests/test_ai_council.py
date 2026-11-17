import os
import unittest
from unittest.mock import patch

import jarvis_ai_council as council


class CouncilTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {"JARVIS_AI_COUNCIL_ALLOW_PAID": "false", "JARVIS_HOSTED_FREE_TIER_CONFIRMED": "true"}, clear=False)
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_free_first_excludes_paid_provider_by_default(self):
        configured = {
            "groq": {"model": "free-model", "call": lambda system, message: "independent answer"},
            "claude": {"model": "paid-capable", "call": lambda system, message: "paid answer"},
        }
        with patch.object(council.router, "_configured_providers", return_value=configured), \
             patch.object(council.router, "_preferred_order", return_value=["claude", "groq"]):
            result = council.run_council("Explain this", "You are JARVIS", 3)
        self.assertEqual(result["status"], "completed")
        self.assertEqual([item["provider"] for item in result["opinions"]], ["groq"])
        self.assertFalse(result["paid_providers_allowed"])

    def test_hosted_free_tier_provider_requires_owner_confirmation(self):
        configured = {
            "groq": {"model": "free-model", "call": lambda system, message: "answer"},
        }
        with patch.dict(os.environ, {"JARVIS_HOSTED_FREE_TIER_CONFIRMED": "false"}), \
             patch.object(council.router, "_configured_providers", return_value=configured), \
             patch.object(council.router, "_preferred_order", return_value=["groq"]):
            result = council.run_council("Review this", "You are JARVIS", 1)
        self.assertEqual(result["status"], "unavailable")
        self.assertEqual(result["error"], "NO_ELIGIBLE_COUNCIL_PROVIDERS")

    def test_paid_providers_require_explicit_server_flag(self):
        os.environ["JARVIS_AI_COUNCIL_ALLOW_PAID"] = "true"
        configured = {
            "claude": {"model": "model-a", "call": lambda system, message: "answer"},
            "groq": {"model": "model-b", "call": lambda system, message: "answer"},
        }
        with patch.object(council.router, "_configured_providers", return_value=configured), \
             patch.object(council.router, "_preferred_order", return_value=["claude", "groq"]):
            result = council.run_council("Review code", "You are JARVIS", 2)
        self.assertEqual(result["status"], "completed")
        self.assertTrue(result["paid_providers_allowed"])
        self.assertEqual(len(result["opinions"]), 2)

    def test_provider_errors_do_not_leak_exception_details(self):
        def fail(system, message):
            raise RuntimeError("private endpoint secret should not leak")
        configured = {"groq": {"model": "test", "call": fail}}
        with patch.object(council.router, "_configured_providers", return_value=configured), \
             patch.object(council.router, "_preferred_order", return_value=["groq"]):
            result = council.run_council("Review code", "You are JARVIS", 1)
        self.assertEqual(result["status"], "unavailable")
        self.assertNotIn("private endpoint secret", str(result))

    def test_input_validation(self):
        self.assertEqual(council.run_council("", "system")["error"], "message_required_or_too_long")
        self.assertEqual(council.run_council("x" * 6001, "system")["error"], "message_required_or_too_long")


if __name__ == "__main__":
    unittest.main()
