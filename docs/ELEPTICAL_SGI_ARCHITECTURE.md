# Eleptical SGI architecture (Super General Intelligence)

## Definition

For this project, **SGI means Super General Intelligence**: a long-term research ambition for a system that can transfer skills across domains, coordinate specialists, plan and revise multi-step work, learn from verified outcomes, and operate reliably under explicit safety and resource constraints.

The label describes the target, not the current capability. This implementation is **not superintelligent or AGI** and does not establish human-level generality, consciousness, or autonomous scientific discovery.

## Practical architecture layers

1. **Goal and planner layer** — existing `eleptical_cognitive_core.validate_plan` validates bounded plans, dependency references, cycles and risk approvals.
2. **Specialist registry** — `eleptical_sgi.Expert` describes expert IDs, capability tags, provider class and enabled state. Metadata does not assert that a model is installed or trained.
3. **Coordinator and scheduler** — `build_sgi_blueprint` assigns each step to the first enabled expert covering all required capability tags and topologically orders dependencies. Missing expertise blocks a step instead of routing it incorrectly.
4. **Safety and human oversight** — medium/high-risk steps remain blocked until their IDs are explicitly approved. This module does not execute any tools.
5. **Meta-review** — `review_progress` provides a bounded review/escalation decision. Evidence only makes a task a candidate for external verification; it never self-certifies success.
6. **Durable checkpointing** — `SGICheckpointStore` persists step state and bounded attempts in SQLite, allowing a caller to resume after interruption.
7. **Learning loop (future integration)** — reviewed outcomes can feed the existing opt-in memory and separately curated training workflow. No online weight updates occur here.

## State and retry policy

Allowed states: pending, running, completed, failed, blocked. Transitions are checked. Completed work cannot silently restart. Retry attempts are bounded (default two, maximum two). The store is a checkpoint ledger, not an execution engine or distributed lock service.

## Run tests

```bash
python -m py_compile eleptical_sgi.py test_eleptical_sgi.py
python -m unittest -v test_eleptical_sgi test_eleptical_cognitive_core
```

## Next research milestones

- Connect the blueprint to a model-backed planner using strict JSON/schema validation and bounded token/time budgets.
- Add real expert health checks and measured benchmark scores; do not infer parameter counts from model names or file sizes.
- Add sandboxed, allow-listed tool adapters with audit logs and approval enforcement.
- Add checkpoint leases/locking before multi-worker execution.
- Evaluate cross-domain transfer, calibration, robustness, task completion, and recovery on held-out benchmarks.
- Train specialist adapters only on reviewed, licensed data and publish hashes plus reproducible evaluation results.

No cloud GPU, paid API, new model download, or remote execution is started by this architecture.
