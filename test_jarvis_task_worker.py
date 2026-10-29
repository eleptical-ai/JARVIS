from __future__ import annotations

import json
import tempfile
import threading
import unittest
from pathlib import Path

import jarvis_task_engine as engine
from jarvis_task_worker import ContinuousTaskWorker, configured_poll_interval


class ContinuousTaskWorkerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.workspace = self.root / "workspace"
        self.workspace.mkdir()
        self.store = engine.TaskStore(str(self.root / "tasks.json"))

    def test_default_poll_interval_is_one_second(self):
        self.assertEqual(configured_poll_interval(None), 1.0)
        self.assertEqual(configured_poll_interval("1"), 1.0)

    def test_poll_interval_is_bounded(self):
        for value in ("nan", "0", "-1", "61", "not-a-number"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                configured_poll_interval(value)

    def test_worker_executes_planned_task_and_persists_heartbeat(self):
        task = self.store.create("Explain something", str(self.workspace))
        worker = ContinuousTaskWorker(self.store, poll_interval=1)
        self.assertEqual(worker.run_once(), 1)
        self.assertEqual(self.store.get(task["task_id"])["status"], "completed")
        self.assertEqual(worker.processed, 1)
        worker._heartbeat("running")
        heartbeat = json.loads(worker.heartbeat_path.read_text(encoding="utf-8"))
        self.assertEqual(heartbeat["status"], "running")
        self.assertEqual(heartbeat["processed_tasks"], 1)
        self.assertNotIn("instruction", str(heartbeat))

    def test_worker_resumes_stale_running_task(self):
        task = self.store.create("Create a calculator app", str(self.workspace))
        (self.workspace / "app.py").write_text("# verified prior step", encoding="utf-8")
        self.store.update(task["task_id"], lambda item: (
            item.update(status="running"),
            item["steps"][0].update(status="completed", result={"path": "app.py", "bytes": 22})
        ))
        worker = ContinuousTaskWorker(self.store)
        self.assertEqual(worker.run_once(), 1)
        self.assertEqual(self.store.get(task["task_id"])["status"], "completed")

    def test_approval_required_task_is_not_auto_executed(self):
        task = self.store.create("Publish this app publicly", str(self.workspace))
        worker = ContinuousTaskWorker(self.store)
        self.assertEqual(worker.run_once(), 0)
        self.assertEqual(self.store.get(task["task_id"])["status"], "approval_required")

    def test_loop_honors_stop_event_and_marks_stopped(self):
        event = threading.Event()
        worker = ContinuousTaskWorker(self.store, stop_event=event, poll_interval=0.1)
        event.set()
        worker.run_forever()
        heartbeat = json.loads(worker.heartbeat_path.read_text(encoding="utf-8"))
        self.assertEqual(heartbeat["status"], "stopped")


if __name__ == "__main__":
    unittest.main()
