# Continuous task worker

## What this slice provides

- Optional continuous polling of the existing bounded task journal, defaulting to a one-second interval.
- A worker loop that executes only tasks already accepted by the deterministic task planner; it does not call AI providers or execute generated code.
- Per-task OS file locks and cross-process journal locks on POSIX hosts, so the HTTP run endpoint and worker cannot execute the same task simultaneously.
- Stale `running` tasks are rechecked and resumed from persisted completed steps after the previous process releases its lock.
- Atomic, minimal heartbeat at `JARVIS_TASK_STORE.worker-heartbeat.json` with PID, timestamp, count, and error type; no task instructions or secrets are written.
- Graceful stop event handling, bounded polling interval, and transient I/O error handling.

## Enable it

For a single always-on gateway process with a persistent local filesystem:

```env
JARVIS_TASK_WORKER_ENABLED=true
JARVIS_TASK_POLL_SECONDS=1
JARVIS_TASK_STORE=/var/lib/jarvis/tasks.json
```

Or run the worker as a process with the same `JARVIS_TASK_STORE` path:

```bash
python jarvis_task_worker.py
```

The web gateway and a separate worker must share the same persistent filesystem and store path. **Do not deploy the standalone worker as a separate Render service with the current JSON journal**: separate Render services do not share their local filesystems. A durable shared PostgreSQL/Valkey queue is a prerequisite for that topology and is not provisioned by this change.

## Important deployment limitation

This repository's default `render.yaml` keeps the existing web service on the free plan and leaves the worker disabled. Free web hosting can sleep and therefore cannot guarantee 24/7 execution. Enabling a worker thread does not override host sleep/restarts. A real 24/7 deployment requires an always-on host plus durable shared storage; any paid resources must be approved separately.

## Safety and scope

The worker uses the existing deterministic task engine. Tasks requiring approval remain blocked; research, AI code generation, and data analysis remain blocked unless their adapters and consent gates are implemented. The heartbeat proves only that the worker loop is alive, not that every task succeeded or AI inference works.

Run tests:

```bash
python -m unittest -v test_jarvis_task_worker test_jarvis_task_engine test_jarvis_task_api
```
