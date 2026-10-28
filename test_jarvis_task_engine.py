from __future__ import annotations

import ast
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import jarvis_task_engine as engine


class TaskEngineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.workspace = self.root / "workspace"
        self.workspace.mkdir()
        self.store = engine.TaskStore(str(self.root / "tasks.json"))

    def test_plan_is_structured_and_bounded(self):
        plan = engine.plan_instruction("Create a calculator app")
        self.assertEqual(plan["kind"], "build_app")
        self.assertEqual([s["action"] for s in plan["steps"]], ["create_file", "test_file"])
        self.assertLessEqual(len(plan["steps"]), engine.MAX_STEPS)

    def test_instruction_size_and_empty_are_rejected(self):
        for value in (" ", "x" * (engine.MAX_INSTRUCTION_CHARS + 1)):
            with self.assertRaises(engine.TaskError):
                engine.plan_instruction(value)

    def test_high_impact_task_requires_approval_and_cannot_run(self):
        task = self.store.create("Publish the app publicly", str(self.workspace))
        self.assertEqual(task["status"], "approval_required")
        with self.assertRaisesRegex(engine.TaskError, "approval_required"):
            self.store.run(task["task_id"])

    def test_create_file_app_and_verify_without_executing_code(self):
        task = self.store.create("Create a calculator app", str(self.workspace))
        result = self.store.run(task["task_id"])
        self.assertEqual(result["status"], "completed")
        app = self.workspace / "app.py"
        self.assertTrue(app.is_file())
        source = app.read_text(encoding="utf-8")
        self.assertIn("JARVIS app workspace ready", source)
        self.assertIn("\n", source)
        ast.parse(source, filename="app.py")
        self.assertTrue(result["steps"][1]["result"]["syntax_valid"])
        self.assertFalse(result["steps"][1]["result"]["executed"])

    def test_file_step_rejects_invalid_python_syntax(self):
        (self.workspace / "app.py").write_text("def broken(:\n    pass\n", encoding="utf-8")
        with self.assertRaisesRegex(engine.TaskError, "generated_file_syntax_invalid"):
            self.store._execute_step("test_file", {}, self.workspace)

    def test_existing_file_is_not_overwritten(self):
        (self.workspace / "app.py").write_text("keep", encoding="utf-8")
        task = self.store.create("Create a calculator app", str(self.workspace))
        result = self.store.run(task["task_id"], max_retries=0)
        self.assertEqual(result["status"], "failed")
        self.assertEqual((self.workspace / "app.py").read_text(), "keep")

    def test_workspace_path_escape_is_rejected(self):
        task = self.store.create("Create a document", str(self.workspace))
        step = {"path": "../escape.txt", "content": "bad"}
        with self.assertRaisesRegex(engine.TaskError, "workspace_path_escape"):
            self.store._execute_step("create_file", step, self.workspace)
        self.assertFalse((self.root / "escape.txt").exists())

    def test_nonexistent_workspace_rejected(self):
        with self.assertRaisesRegex(engine.TaskError, "existing_directory"):
            self.store.create("Make a note", str(self.root / "missing"))

    def test_retries_are_bounded_and_recoverable(self):
        task = self.store.create("Explain something", str(self.workspace))
        original = self.store._execute_step
        calls = {"count": 0}

        def flaky(action, step, workspace):
            calls["count"] += 1
            if calls["count"] == 1:
                raise OSError("temporary failure")
            return original(action, step, workspace)

        with patch.object(self.store, "_execute_step", side_effect=flaky):
            result = self.store.run(task["task_id"], max_retries=1)
        self.assertEqual(result["status"], "completed")
        self.assertEqual(calls["count"], 2)
        self.assertTrue(any(e["event"] == "step_recovered" for e in result["events"]))

    def test_retry_limit_cannot_be_unbounded(self):
        task = self.store.create("Explain something", str(self.workspace))
        with self.assertRaisesRegex(engine.TaskError, "retry_limit_out_of_range"):
            self.store.run(task["task_id"], max_retries=100)

    def test_failed_step_records_sanitized_error_and_stops(self):
        task = self.store.create("Explain something", str(self.workspace))
        with patch.object(self.store, "_execute_step", side_effect=RuntimeError("secret detail")):
            result = self.store.run(task["task_id"], max_retries=0)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["steps"][0]["error"], "RuntimeError")
        self.assertNotIn("secret detail", str(result))

    def test_cancel_and_resume_persist_state(self):
        task = self.store.create("Explain something", str(self.workspace))
        cancelled = self.store.cancel(task["task_id"])
        self.assertEqual(cancelled["status"], "cancelled")
        with self.assertRaisesRegex(engine.TaskError, "task_cancelled"):
            self.store.run(task["task_id"])
        resumed = self.store.create("Create a calculator app", str(self.workspace))
        # Simulate interruption after step 1 was durably recorded.
        (self.workspace / "app.py").write_text("# existing verified output", encoding="utf-8")
        self.store.update(resumed["task_id"], lambda item: (
            item.update(status="running"),
            item["steps"][0].update(status="completed", result={"path": "app.py", "bytes": 25})
        ))
        final = self.store.run(resumed["task_id"])
        self.assertEqual(final["status"], "completed")
        reloaded = engine.TaskStore(str(self.root / "tasks.json")).get(resumed["task_id"])
        self.assertEqual(reloaded["status"], "completed")
        self.assertEqual((self.workspace / "app.py").read_text(), "# existing verified output")

    def test_cancellation_between_initial_read_and_start_is_preserved(self):
        task = self.store.create("Explain something", str(self.workspace))
        original_get = self.store.get
        state = {"injected": False}

        def cancel_after_initial_read(task_id):
            result = original_get(task_id)
            if not state["injected"]:
                state["injected"] = True
                self.store.cancel(task_id)
            return result

        with patch.object(self.store, "get", side_effect=cancel_after_initial_read):
            with self.assertRaisesRegex(engine.TaskError, "task_cancelled"):
                self.store.run(task["task_id"])

        self.assertEqual(original_get(task["task_id"])["status"], "cancelled")

    def test_cancellation_during_final_step_is_not_overwritten(self):
        task = self.store.create("Explain something", str(self.workspace))
        original = self.store._execute_step

        def cancel_while_step_runs(action, step, workspace):
            result = original(action, step, workspace)
            self.store.cancel(task["task_id"])
            return result

        with patch.object(self.store, "_execute_step", side_effect=cancel_while_step_runs):
            result = self.store.run(task["task_id"], max_retries=0)

        self.assertEqual(result["status"], "cancelled")
        self.assertEqual(result["steps"][0]["status"], "completed")

    def test_secret_like_assignments_are_redacted_from_persisted_instruction(self):
        task = self.store.create("Write a note with API_KEY=supersecretvalue", str(self.workspace))
        raw = (self.root / "tasks.json").read_text(encoding="utf-8")
        self.assertNotIn("supersecretvalue", raw)
        self.assertIn("[REDACTED_CREDENTIAL_ASSIGNMENT]", raw)
        self.assertNotIn("supersecretvalue", task["instruction"])

    def test_persistent_store_is_private_where_supported(self):
        task = self.store.create("Make a note", str(self.workspace))
        self.assertTrue(task["task_id"].startswith("task_"))
        if hasattr(Path, "stat"):
            self.assertEqual((self.root / "tasks.json").stat().st_mode & 0o077, 0)


if __name__ == "__main__":
    unittest.main()
