"""Optional continuous consumer for JARVIS' bounded local task journal.

Run in the same process/storage environment as the gateway. This worker never
executes generated code or calls an AI provider; it delegates to TaskStore.run().
"""
from __future__ import annotations

import json
import os
import signal
import threading
import time
from pathlib import Path
from typing import Callable

import jarvis_task_engine

MIN_POLL_SECONDS = 0.1
MAX_POLL_SECONDS = 60.0


def configured_poll_interval(value: str | None = None) -> float:
    raw = value if value is not None else os.getenv("JARVIS_TASK_POLL_SECONDS", "1")
    try:
        interval = float(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError("invalid_task_poll_interval") from exc
    if not MIN_POLL_SECONDS <= interval <= MAX_POLL_SECONDS:
        raise ValueError("task_poll_interval_out_of_range")
    return interval


class ContinuousTaskWorker:
    """Poll a TaskStore, execute eligible work, and publish a minimal heartbeat."""

    def __init__(
        self,
        store: jarvis_task_engine.TaskStore,
        *,
        poll_interval: float = 1.0,
        stop_event: threading.Event | None = None,
        clock: Callable[[], float] = time.time,
        logger: Callable[[str], None] | None = None,
    ):
        self.store = store
        self.poll_interval = configured_poll_interval(str(poll_interval))
        self.stop_event = stop_event or threading.Event()
        self.clock = clock
        self.logger = logger or (lambda _message: None)
        self.heartbeat_path = self.store.path.with_name(self.store.path.name + ".worker-heartbeat.json")
        self.processed = 0
        self.last_error = ""

    def _heartbeat(self, status: str) -> None:
        payload = {
            "status": status,
            "pid": os.getpid(),
            "updated_at": self.clock(),
            "processed_tasks": self.processed,
            "last_error": self.last_error[:80],
        }
        self.heartbeat_path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.heartbeat_path.with_suffix(self.heartbeat_path.suffix + ".tmp")
        with open(temp, "w", encoding="utf-8") as handle:
            try:
                os.chmod(temp, 0o600)
            except OSError:
                pass
            json.dump(payload, handle)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, self.heartbeat_path)

    def run_once(self) -> int:
        """Run eligible tasks once. Running tasks are included for crash recovery."""
        count = 0
        for task in self.store.list():
            if self.stop_event.is_set():
                break
            if task.get("status") not in ("planned", "running"):
                continue
            try:
                result = self.store.run(task["task_id"])
                if result.get("status") == "completed":
                    count += 1
            except jarvis_task_engine.TaskError as exc:
                # Another consumer may own this task lock. Do not treat that as a worker failure.
                if str(exc) != "task_already_running":
                    self.last_error = str(exc)[:80]
                    self.logger("task skipped: " + str(exc)[:80])
            except Exception as exc:
                self.last_error = type(exc).__name__
                self.logger("task execution failed: " + self.last_error)
        self.processed += count
        return count

    def run_forever(self) -> None:
        self._heartbeat("running")
        try:
            while not self.stop_event.is_set():
                try:
                    self.run_once()
                    self.last_error = ""
                except (OSError, ValueError, RuntimeError) as exc:
                    # Keep the loop alive on transient journal/IO failures; no unbounded retry burst.
                    self.last_error = type(exc).__name__
                    self.logger("worker loop error: " + self.last_error)
                self._heartbeat("running")
                self.stop_event.wait(self.poll_interval)
        finally:
            self._heartbeat("stopped")


def main() -> None:
    store = jarvis_task_engine.TaskStore()
    worker = ContinuousTaskWorker(store, poll_interval=configured_poll_interval())
    for sig in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sig, lambda _signum, _frame: worker.stop_event.set())
    worker.run_forever()


if __name__ == "__main__":
    main()
