from __future__ import annotations

import http.client
import json
import os
import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import jarvis_cloud
import jarvis_task_engine


class TaskApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original_token = jarvis_cloud.API_TOKEN
        cls.original_store = jarvis_cloud.TASK_STORE
        cls.tmp = tempfile.TemporaryDirectory()
        cls.root = Path(cls.tmp.name)
        cls.root.mkdir(exist_ok=True)
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), jarvis_cloud.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.port = cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)
        jarvis_cloud.API_TOKEN = cls.original_token
        jarvis_cloud.TASK_STORE = cls.original_store
        cls.tmp.cleanup()

    def setUp(self):
        self.work_root = self.root / "workspaces"
        self.work_root.mkdir(exist_ok=True)
        jarvis_cloud.API_TOKEN = "task-test-token"
        tasks_path = self.root / "tasks.json"
        tasks_path.unlink(missing_ok=True)
        jarvis_cloud.TASK_STORE = jarvis_task_engine.TaskStore(str(tasks_path))
        self.env = patch.dict(os.environ, {"JARVIS_TASK_WORKSPACE": str(self.work_root)})
        self.env.start()
        self.addCleanup(self.env.stop)

    def request(self, method, path, body=None, token="task-test-token"):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
        headers = {}
        if body is not None:
            headers["Content-Type"] = "application/json"
            encoded = json.dumps(body).encode("utf-8")
        else:
            encoded = None
        if token:
            headers["Authorization"] = "Bearer " + token
        conn.request(method, path, body=encoded, headers=headers)
        response = conn.getresponse()
        raw = response.read()
        status = response.status
        conn.close()
        return status, json.loads(raw.decode("utf-8")) if raw else {}

    def test_task_endpoints_require_auth(self):
        status, data = self.request("GET", "/api/tasks", token=None)
        self.assertEqual(status, 401)
        self.assertEqual(data["error"], "unauthorized")
        status, data = self.request("POST", "/api/tasks", {"instruction": "Create a note"}, token=None)
        self.assertEqual(status, 401)

    def test_create_run_and_list_task_without_leaking_workspace_path(self):
        status, data = self.request("POST", "/api/tasks", {"instruction": "Create a calculator app"})
        self.assertEqual(status, 201)
        task_id = data["task"]["task_id"]
        self.assertEqual(data["task"]["status"], "planned")
        self.assertNotIn("workspace", data["task"])
        status, data = self.request("POST", "/api/tasks/run", {"task_id": task_id})
        self.assertEqual(status, 200)
        self.assertEqual(data["task"]["status"], "completed")
        status, data = self.request("GET", "/api/tasks")
        self.assertEqual(status, 200)
        self.assertEqual(data["count"], 1)
        self.assertNotIn("workspace", data["tasks"][0])

    def test_approval_gate_is_enforced_at_api(self):
        status, data = self.request("POST", "/api/tasks", {"instruction": "Publish this app publicly"})
        self.assertEqual(status, 201)
        task_id = data["task"]["task_id"]
        status, data = self.request("POST", "/api/tasks/run", {"task_id": task_id})
        self.assertEqual(status, 409)
        self.assertEqual(data["error"], "approval_required")

    def test_cancel_task(self):
        status, data = self.request("POST", "/api/tasks", {"instruction": "Explain this topic"})
        task_id = data["task"]["task_id"]
        status, data = self.request("POST", "/api/tasks/cancel", {"task_id": task_id})
        self.assertEqual(status, 200)
        self.assertEqual(data["task"]["status"], "cancelled")

    def test_status_dashboard_is_served_without_task_store_details(self):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=3)
        conn.request("GET", "/status")
        response = conn.getresponse()
        content_type = response.getheader("Content-Type", "")
        raw = response.read().decode("utf-8")
        status = response.status
        conn.close()
        self.assertEqual(status, 200)
        self.assertIn("text/html", content_type)
        self.assertIn("Project completion dashboard", raw)
        self.assertIn("not a claim that JARVIS is production-complete", raw)

    def test_invalid_task_id_rejected(self):
        status, data = self.request("POST", "/api/tasks/run", {"task_id": "../../etc/passwd"})
        self.assertEqual(status, 400)
        self.assertEqual(data["error"], "invalid_task_id")


if __name__ == "__main__":
    unittest.main()
