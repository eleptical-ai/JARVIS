"""Bounded, resumable task orchestration for JARVIS (stdlib only).

This module plans from conservative intent rules and executes only explicit safe
actions. It never executes model-generated code or shell commands.
"""
from __future__ import annotations

import ast
import json
try:
    import fcntl  # POSIX process locks used by the Render/Linux worker.
except ImportError:  # pragma: no cover - non-POSIX platforms retain thread-level locking.
    fcntl = None
import json
import os
import re
import threading
import time
from contextlib import contextmanager
import uuid
from pathlib import Path
from typing import Callable

MAX_TASKS = 200
MAX_INSTRUCTION_CHARS = 8000
MAX_STEPS = 12
MAX_ATTEMPTS = 2
_ACTIONS = {"analyze_text", "calculate", "create_file", "research", "generate_code", "analyze_data", "build_app"}
_DANGEROUS = re.compile(r"\b(delete|wipe|format|shutdown|purchase|buy|pay|transfer|publish|deploy|send email|upload publicly|change password|rotate key)\b", re.I)
_SECRETISH = re.compile(r"(?i)(api[_-]?key|access[_-]?token|password|secret)\s*[:=]\s*\S+")


class TaskError(ValueError):
    """Invalid task input or state transition."""


def _now() -> float:
    return time.time()


def _clean_instruction(instruction: str) -> str:
    if not isinstance(instruction, str) or not instruction.strip():
        raise TaskError("instruction_required")
    if len(instruction) > MAX_INSTRUCTION_CHARS:
        raise TaskError("instruction_too_long")
    # Avoid persisting obvious inline credential assignments in the task record.
    return _SECRETISH.sub("[REDACTED_CREDENTIAL_ASSIGNMENT]", instruction.strip())


def plan_instruction(instruction: str) -> dict:
    """Return a conservative, deterministic plan; no generated plan is executable code."""
    safe = _clean_instruction(instruction)
    low = safe.lower()
    if _DANGEROUS.search(low):
        kind = "approval_required"
        actions = [{"action": "approval_gate", "description": "Review the requested high-impact action", "status": "blocked"}]
    elif any(word in low for word in ("calculator app", "create an app", "build an app", "web app")):
        kind = "build_app"
        actions = [
            {"action": "create_file", "description": "Create a minimal application source file in the task workspace", "status": "pending", "path": "app.py", "content": "# Generated starter application\nprint('JARVIS app workspace ready')\n"},
            {"action": "test_file", "description": "Verify the generated file exists and is non-empty", "status": "pending"},
        ]
    elif any(word in low for word in ("write code", "generate code", "coding", "script", "python program", "implement")):
        kind = "generate_code"
        actions = [{"action": "generate_code", "description": "Draft code for review; execution is disabled", "status": "blocked"}]
    elif any(word in low for word in ("csv", "spreadsheet", "analyze data", "dataset")):
        kind = "analyze_data"
        actions = [{"action": "analyze_data", "description": "Analyze a user-provided data file in the workspace", "status": "blocked"}]
    elif any(word in low for word in ("research", "find sources", "compare sources", "search web")):
        kind = "research"
        actions = [{"action": "research", "description": "Search public sources and cite results when a research adapter is configured", "status": "blocked"}]
    elif any(word in low for word in ("document", "write a report", "create a file", "make a note")):
        kind = "create_document"
        filename = "notes.txt"
        actions = [{"action": "create_file", "description": "Create a starter document in the task workspace", "status": "pending", "path": filename, "content": safe + "\n"}]
    else:
        kind = "assistant_task"
        actions = [{"action": "analyze_text", "description": "Record and classify the request; no external AI call is made", "status": "pending"}]
    return {"kind": kind, "instruction": safe, "requires_approval": kind == "approval_required",
            "steps": actions[:MAX_STEPS], "planner": "deterministic_rules_v1"}


class TaskStore:
    """Atomic JSON task journal. Intended for one trusted gateway operator, not multi-tenant use."""
    def __init__(self, path: str | None = None):
        self.path = Path(path or os.getenv("JARVIS_TASK_STORE", str(Path.home() / ".jarvis" / "tasks.json")))
        self._lock = threading.RLock()

    @contextmanager
    def _process_lock(self):
        """Cross-process store lock; required when the web process and worker share a journal."""
        lock_path = self.path.with_name(self.path.name + ".store.lock")
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        handle = open(lock_path, "a+", encoding="utf-8")
        try:
            if fcntl is not None:
                fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            yield
        finally:
            if fcntl is not None:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
            handle.close()

    def _read(self) -> dict:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) and isinstance(data.get("tasks"), dict) else {"tasks": {}}
        except (OSError, json.JSONDecodeError):
            return {"tasks": {}}

    def _write(self, data: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + "." + uuid.uuid4().hex + ".tmp")
        try:
            with open(tmp, "w", encoding="utf-8") as handle:
                try:
                    os.chmod(tmp, 0o600)
                except OSError:
                    pass
                json.dump(data, handle, ensure_ascii=False, indent=2)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp, self.path)
            try:
                os.chmod(self.path, 0o600)
            except OSError:
                pass
        finally:
            try:
                tmp.unlink(missing_ok=True)
            except OSError:
                pass

    def create(self, instruction: str, workspace: str) -> dict:
        plan = plan_instruction(instruction)
        root = Path(workspace).expanduser().resolve()
        if not root.exists() or not root.is_dir():
            raise TaskError("workspace_must_be_an_existing_directory")
        task_id = "task_" + uuid.uuid4().hex[:16]
        task = {"task_id": task_id, **plan, "workspace": str(root), "status": "approval_required" if plan["requires_approval"] else "planned",
                "created_at": _now(), "updated_at": _now(), "attempts": 0, "events": []}
        with self._lock, self._process_lock():
            data = self._read()
            data["tasks"][task_id] = task
            while len(data["tasks"]) > MAX_TASKS:
                oldest = min(data["tasks"], key=lambda key: data["tasks"][key].get("created_at", 0))
                if oldest == task_id and len(data["tasks"]) > 1:
                    oldest = next(key for key in data["tasks"] if key != task_id)
                data["tasks"].pop(oldest, None)
            self._write(data)
        return task

    def get(self, task_id: str) -> dict | None:
        with self._lock, self._process_lock():
            task = self._read()["tasks"].get(task_id)
            return dict(task) if task else None

    def list(self) -> list[dict]:
        with self._lock, self._process_lock():
            tasks = list(self._read()["tasks"].values())
        return sorted(tasks, key=lambda item: item.get("created_at", 0), reverse=True)

    def update(self, task_id: str, mutate: Callable[[dict], None]) -> dict:
        with self._lock, self._process_lock():
            data = self._read()
            task = data["tasks"].get(task_id)
            if task is None:
                raise TaskError("task_not_found")
            mutate(task)
            task["updated_at"] = _now()
            self._write(data)
            return dict(task)

    def cancel(self, task_id: str) -> dict:
        def apply(task):
            if task["status"] in ("completed", "failed", "cancelled"):
                raise TaskError("task_not_cancellable")
            task["status"] = "cancelled"
            task["events"].append({"event": "cancelled", "at": _now()})
        return self.update(task_id, apply)

    def run(self, task_id: str, *, max_retries: int = MAX_ATTEMPTS) -> dict:
        """Run one task under a process-wide per-task lock.

        If a worker dies, the OS releases the lock; the persisted completed-step state
        then allows a later worker to resume safely. Concurrent web/worker runs fail closed.
        """
        if not isinstance(task_id, str) or not re.fullmatch(r"task_[a-f0-9]{16}", task_id):
            raise TaskError("task_not_found")
        lock_path = self.path.with_name(self.path.name + "." + task_id + ".run.lock")
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        with open(lock_path, "a+", encoding="utf-8") as lock_handle:
            if fcntl is not None:
                try:
                    fcntl.flock(lock_handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError as exc:
                    raise TaskError("task_already_running") from exc
            try:
                return self._run_locked(task_id, max_retries=max_retries)
            finally:
                if fcntl is not None:
                    fcntl.flock(lock_handle.fileno(), fcntl.LOCK_UN)

    def _run_locked(self, task_id: str, *, max_retries: int = MAX_ATTEMPTS) -> dict:
        task = self.get(task_id)
        if task is None:
            raise TaskError("task_not_found")
        if task["status"] == "cancelled":
            raise TaskError("task_cancelled")
        if task["status"] == "approval_required":
            raise TaskError("approval_required")
        if task["status"] == "completed":
            return task
        if not 0 <= max_retries <= MAX_ATTEMPTS:
            raise TaskError("retry_limit_out_of_range")
        workspace = Path(task["workspace"]).resolve()
        workspace.mkdir(parents=True, exist_ok=True)
        self.update(task_id, lambda item: item.update(status="running", attempts=item.get("attempts", 0) + 1))
        try:
            for index, step in enumerate(task["steps"]):
                current = self.get(task_id)
                if current["status"] == "cancelled":
                    return current
                if step["status"] == "completed":
                    continue
                action = step["action"]
                try:
                    result = self._execute_step(action, step, workspace)
                    def mark_done(item, i=index, res=result):
                        item["steps"][i]["status"] = "completed"
                        item["steps"][i]["result"] = res
                        item["events"].append({"event": "step_completed", "step": i, "at": _now()})
                    self.update(task_id, mark_done)
                except TaskError as exc:
                    # Validation/permission failures are permanent: never retry them.
                    def mark_permanent_failure(item, i=index, err=str(exc)):
                        item["steps"][i]["status"] = "failed"
                        item["steps"][i]["error"] = err
                        item["status"] = "failed"
                        item["events"].append({"event": "step_failed", "step": i, "error": err, "at": _now()})
                    return self.update(task_id, mark_permanent_failure)
                except Exception as exc:
                    # Bounded retry only for transient exceptions from safe local actions.
                    recovered = False
                    for retry in range(max_retries):
                        try:
                            result = self._execute_step(action, step, workspace)
                            def mark_retry_done(item, i=index, res=result):
                                item["steps"][i]["status"] = "completed"
                                item["steps"][i]["result"] = res
                                item["events"].append({"event": "step_recovered", "step": i, "retry": retry + 1, "at": _now()})
                            self.update(task_id, mark_retry_done)
                            recovered = True
                            break
                        except Exception:
                            continue
                    if not recovered:
                        safe_error = type(exc).__name__
                        def mark_failed(item, i=index, err=safe_error):
                            item["steps"][i]["status"] = "failed"
                            item["steps"][i]["error"] = err
                            item["status"] = "failed"
                            item["events"].append({"event": "step_failed", "step": i, "error": err, "at": _now()})
                        return self.update(task_id, mark_failed)
            return self.update(task_id, lambda item: item.update(status="completed"))
        except TaskError as exc:
            if str(exc) == "task_cancelled":
                return self.get(task_id) or task
            self.update(task_id, lambda item: item.update(status="blocked", error=str(exc)))
            raise

    @staticmethod
    def _execute_step(action: str, step: dict, workspace: Path) -> dict:
        if action == "create_file":
            relative = step.get("path", "")
            if not isinstance(relative, str) or not relative or Path(relative).is_absolute():
                raise TaskError("invalid_workspace_path")
            target = (workspace / relative).resolve()
            if target != workspace and workspace not in target.parents:
                raise TaskError("workspace_path_escape")
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                raise TaskError("refusing_to_overwrite_existing_file")
            content = step.get("content", "")
            if not isinstance(content, str) or len(content) > 100_000:
                raise TaskError("file_content_too_large")
            target.write_text(content, encoding="utf-8")
            return {"path": str(target.relative_to(workspace)), "bytes": target.stat().st_size}
        if action == "test_file":
            target = (workspace / "app.py").resolve()
            if workspace not in target.parents or not target.is_file() or target.stat().st_size == 0:
                raise TaskError("generated_file_test_failed")
            try:
                ast.parse(target.read_text(encoding="utf-8"), filename="app.py")
            except (SyntaxError, UnicodeDecodeError) as exc:
                raise TaskError("generated_file_syntax_invalid") from exc
            return {"path": "app.py", "exists": True, "non_empty": True,
                    "syntax_valid": True, "executed": False}
        if action == "analyze_text":
            return {"classification": "assistant_task", "external_ai_called": False}
        if action in {"research", "generate_code", "analyze_data", "build_app"}:
            raise TaskError("action_requires_configured_adapter_and_explicit_consent")
        raise TaskError("action_not_allowlisted")
