"""Tests for Eleptical cognitive orchestration primitives."""
import tempfile
import unittest
from pathlib import Path

import eleptical_cognitive_core as cognitive


class CognitiveCoreTests(unittest.TestCase):
    def test_valid_low_risk_plan_is_ready_but_not_executed(self):
        result = cognitive.validate_plan({"steps": [
            {"id": "a", "task": "Inspect local documentation", "risk": "low"},
            {"id": "b", "task": "Summarize findings", "risk": "low", "depends_on": ["a"]},
        ]})
        self.assertTrue(result["valid"])
        self.assertTrue(result["ready_for_supervised_execution"])
        self.assertFalse(result["execution_performed"])

    def test_medium_and_high_risk_steps_need_explicit_approval(self):
        plan = {"steps": [{"id": "a", "task": "Change account settings", "risk": "high"}]}
        self.assertFalse(cognitive.validate_plan(plan)["ready_for_supervised_execution"])
        approved = cognitive.validate_plan(plan, approved_step_ids={"a"})
        self.assertTrue(approved["ready_for_supervised_execution"])

    def test_unknown_dependency_rejected(self):
        with self.assertRaises(cognitive.CognitivePlanError):
            cognitive.validate_plan({"steps": [{"id": "a", "task": "x", "depends_on": ["missing"]}]})

    def test_dependency_cycle_rejected(self):
        with self.assertRaises(cognitive.CognitivePlanError):
            cognitive.validate_plan({"steps": [
                {"id": "a", "task": "a", "depends_on": ["b"]},
                {"id": "b", "task": "b", "depends_on": ["a"]},
            ]})

    def test_plan_size_and_duplicate_ids_rejected(self):
        with self.assertRaises(cognitive.CognitivePlanError):
            cognitive.validate_plan({"steps": [{"id": "a", "task": "one"}, {"id": "a", "task": "two"}]})
        with self.assertRaises(cognitive.CognitivePlanError):
            cognitive.validate_plan({"steps": [{"id": str(i), "task": "x"} for i in range(13)]})

    def test_memory_requires_explicit_consent_and_deduplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "memory.sqlite"
            with self.assertRaises(PermissionError):
                cognitive.remember_outcome(db, task="task", outcome="done")
            first = cognitive.remember_outcome(db, task="task", outcome="done", consent=True)
            second = cognitive.remember_outcome(db, task="task", outcome="done", consent=True)
            self.assertEqual(first, second)
            self.assertEqual(len(cognitive.recall_outcomes(db)), 1)

    def test_evaluation_never_claims_automatic_verification(self):
        result = cognitive.evaluate_result(expected="tests pass", observed="CI pending", evidence=["run/123"])
        self.assertEqual(result["status"], "needs_human_review")
        self.assertFalse(result["automatically_verified"])


if __name__ == "__main__":
    unittest.main()
