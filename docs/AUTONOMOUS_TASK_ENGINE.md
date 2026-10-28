# JARVIS autonomous task engine

## What is implemented in this change

- Authenticated API endpoints: `POST /api/tasks`, `GET /api/tasks`, `POST /api/tasks/run`, and `POST /api/tasks/cancel`.
- Deterministic, bounded planning from natural-language intent. Each task has a kind, steps, timestamps, status, and events.
- Atomic JSON persistence with restrictive file permissions where supported, bounded history, basic inline credential-assignment redaction, and resumable completed-step state.
- Per-task workspace directories under `JARVIS_TASK_WORKSPACE` (default: `~/.jarvis/workspaces`). The API does not accept an arbitrary client workspace path.
- Allowlisted file creation and a non-executing starter-app verification step. Absolute paths, path traversal, overwrites, oversized files, and unknown actions are rejected.
- Approval-required state for detected high-impact actions. The run endpoint refuses these tasks.
- Bounded retries for unexpected recoverable local exceptions, no retries for permanent validation/permission failures, sanitized error types, and cancellation checks between steps.
- Unit and HTTP API tests in `test_jarvis_task_engine.py` and `test_jarvis_task_api.py`.

## API examples

Use a server-side configured `JARVIS_API_TOKEN`. Do not place it in source code, generated projects, model prompts, or public browser bundles.

Create a task:

```http
POST /api/tasks
Authorization: Bearer <server-token>
Content-Type: application/json

{"instruction":"Create a calculator app"}
```

The response includes a task ID and a short plan. Run it:

```http
POST /api/tasks/run
Authorization: Bearer <server-token>
Content-Type: application/json

{"task_id":"task_<id>"}
```

List tasks with `GET /api/tasks`. Cancel a task with `POST /api/tasks/cancel` and the same JSON body shape as run. Workspace absolute paths are not returned to the API client.

## Safety and honest limitations

- **This is a first bounded slice, not a fully autonomous software engineer.** The planner uses deterministic intent rules, not an LLM-generated structured plan. A calculator-app request currently creates a minimal starter `app.py`; it does not implement a complete calculator UI.
- Research, generated-code drafting, and data-analysis steps are explicitly blocked until dedicated adapters and consent flows exist. They do not silently call a hosted model or send user content to a provider.
- No generated code or shell command is executed. The file existence check is not a syntax check and does not prove the app works.
- Approval detection is heuristic and is not a complete authorization policy. Every future tool must enforce its own permission checks; high-impact operations must not be added merely by expanding the keyword list.
- Cancellation is cooperative and checked between steps; it cannot interrupt an already-running synchronous operation.
- The JSON task store is intended for a **single trusted gateway operator**. It is not tenant-isolated, encrypted at rest, or safe for multi-user hosting without an authenticated identity/ownership layer and an explicit storage-security design.
- Regex redaction catches only obvious inline credential assignments. Do not put secrets or sensitive personal data in task instructions.
- Task state is bounded to 200 tasks. Completed/failed task cleanup and user-facing deletion controls are not yet implemented.
- Workspace sandboxing here means path confinement and no code execution; it is not an OS/container sandbox. Dependency installation, browser actions, purchases, publishing, and production deployment are not implemented.
- Local model routing already exists elsewhere in JARVIS, but this task engine intentionally does not invoke it yet. A future adapter must respect privacy settings and require explicit consent before transmitting private task content to a hosted provider.

## Test

Run:

```bash
python -m unittest -v test_jarvis_task_engine test_jarvis_task_api
```

CI verified on commit `63a7a982d3522eed9d32d256926e455d6b84ae54`: the main Python job passed 142 tests plus 4 AI Council tests, and the Python/Excel workflow passed syntax, manifest, JavaScript, and unit-test checks. A passing mocked/local test does not establish live provider, production deployment, or multi-user isolation.
