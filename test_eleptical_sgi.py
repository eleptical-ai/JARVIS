"""Tests for Eleptical SGI expert routing and durable checkpoints."""
import tempfile
import unittest
from pathlib import Path

from eleptical_sgi import Expert, SGICheckpointStore, build_sgi_blueprint, review_progress


class SGIArchitectureTests(unittest.TestCase):
    def setUp(self):
        self.experts = [
            Expert("local-reasoner", ("reasoning", "planning")),
            Expert("local-coder", ("coding",)),
            Expert("disabled-web", ("research",), enabled=False),
        ]

    def test_routes_specialist_and_orders_dependencies(self):
        plan = {"steps": [
            {"id": "implement", "task": "Implement module", "risk": "low", "depends_on": ["research"], "required_capabilities": ["coding"]},
            {"id": "research", "task": "Review docs", "risk": "low", "required_capabilities": ["reasoning"]},
        ]}
        result = build_sgi_blueprint("Build feature", plan, self.experts)
        self.assertEqual([s["id"] for s in result["steps"]], ["research", "implement"])
        self.assertEqual(result["steps"][0]["expert_id"], "local-reasoner")
        self.assertEqual(result["steps"][1]["expert_id"], "local-coder")
        self.assertFalse(result["execution_performed"])

    def test_unavailable_expert_blocks_instead_of_misrouting(self):
        result = build_sgi_blueprint(
            "Search web", {"steps": [{"id": "s", "task": "Research", "risk": "low", "required_capabilities": ["research"]}]},
            self.experts,
        )
        self.assertEqual(result["steps"][0]["status"], "blocked")
        self.assertIn("s", result["unrouted_steps"])

    def test_approval_blocks_high_risk_step_until_approved(self):
        plan = {"steps": [{"id": "publish", "task": "Publish changes", "risk": "high", "required_capabilities": ["coding"]}]}
        blocked = build_sgi_blueprint("Publish", plan, self.experts)
        self.assertEqual(blocked["steps"][0]["status"], "blocked")
        approved = build_sgi_blueprint("Publish", plan, self.experts, approved_step_ids={"publish"})
        self.assertEqual(approved["steps"][0]["status"], "pending")

    def test_expert_registry_rejects_duplicate_ids_and_invalid_provider(self):
        with self.assertRaises(ValueError):
            build_sgi_blueprint("x", {"steps": [{"id": "a", "task": "x", "risk": "low"}]},
                                [Expert("same", ("coding",)), Expert("same", ("reasoning",))])
        with self.assertRaises(ValueError):
            build_sgi_blueprint("x", {"steps": [{"id": "a", "task": "x", "risk": "low"}]},
                                [Expert("bad", ("coding",), provider="unknown")])

    def test_meta_review_is_bounded_and_never_self_certifies(self):
        self.assertEqual(review_progress(review_round=0, unresolved_issues=["test failed"])["decision"], "revise_or_escalate")
        self.assertEqual(review_progress(review_round=3, unresolved_issues=["still failing"])["decision"], "stop_and_escalate")
        self.assertEqual(review_progress(review_round=1, evidence=["ci/run/1"])["decision"], "candidate_for_external_verification")
        self.assertFalse(review_progress(review_round=1, evidence=["ci/run/1"])["automatically_verified"])

    def test_checkpoint_state_transitions_and_retry_budget(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = SGICheckpointStore(Path(tmp) / "sgi.sqlite", max_retries=1)
            blueprint = build_sgi_blueprint("Goal", {"steps": [{"id": "a", "task": "do", "risk": "low"}]}, self.experts)
            store.initialize("task-1", blueprint)
            self.assertEqual(store.transition("task-1", "a", "running")["attempts"], 1)
            store.transition("task-1", "a", "failed")
            store.transition("task-1", "a", "pending", retry=True)
            self.assertEqual(store.transition("task-1", "a", "running")["attempts"], 2)
            store.transition("task-1", "a", "completed")
            with self.assertRaises(ValueError):
                store.transition("task-1", "a", "pending", retry=True)
            self.assertEqual(store.snapshot("task-1")[0]["state"], "completed")

    def test_unknown_steps_and_invalid_transitions_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = SGICheckpointStore(Path(tmp) / "sgi.sqlite")
            blueprint = build_sgi_blueprint("Goal", {"steps": [{"id": "a", "task": "do", "risk": "low"}]}, self.experts)
            store.initialize("task", blueprint)
            with self.assertRaises(KeyError):
                store.transition("task", "missing", "running")
            with self.assertRaises(ValueError):
                store.transition("task", "a", "completed")


if __name__ == "__main__":
    unittest.main()
