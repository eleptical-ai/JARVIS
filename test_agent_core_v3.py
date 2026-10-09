"""Regression tests for JARVIS core behavior; run with python -m unittest -v."""
import os
import tempfile
import unittest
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


if __name__ == "__main__":
    unittest.main()
