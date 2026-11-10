"""Eleptical Super General Intelligence (SGI) orchestration scaffold.

SGI here names a research direction, not a claim of achieved superintelligence.
This module coordinates specialist metadata, validated plans, approvals and
durable checkpoints. It does not invoke models, execute tools, or self-modify.
"""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from eleptical_cognitive_core import validate_plan, CognitivePlanError

MAX_EXPERTS = 64
MAX_REVIEW_ROUNDS = 3
MAX_RETRIES = 2
STEP_STATES = {"pending", "running", "completed", "failed", "blocked"}
ALLOWED_TRANSITIONS = {
    "pending": {"running", "blocked"},
    "running": {"completed", "failed", "pending"},
    "failed": {"pending", "blocked"},
    "blocked": {"pending"},
    "completed": set(),
}


@dataclass(frozen=True)
class Expert:
    expert_id: str
    capabilities: tuple[str, ...]
    provider: str = "local"
    model: str | None = None
    enabled: bool = True


def validate_experts(experts: list[Expert]) -> list[Expert]:
    """Validate metadata-only specialist registry; never downloads models."""
    if not isinstance(experts, list) or not 1 <= len(experts) <= MAX_EXPERTS:
        raise ValueError("registry must contain 1 to %d experts" % MAX_EXPERTS)
    seen: set[str] = set()
    normalized = []
    for expert in experts:
        if not isinstance(expert, Expert):
            raise ValueError("registry entries must be Expert records")
        if not expert.expert_id or len(expert.expert_id) > 80 or expert.expert_id in seen:
            raise ValueError("expert IDs must be unique non-empty strings")
        if not expert.capabilities or any(
            not isinstance(cap, str) or not cap.strip() or len(cap) > 60
            for cap in expert.capabilities
        ):
            raise ValueError("each expert needs valid capability tags")
        if expert.provider not in {"local", "approved_remote", "human"}:
            raise ValueError("unsupported provider class")
        if expert.provider == "approved_remote" and not expert.enabled:
            normalized.append(expert)
        seen.add(expert.expert_id)
        normalized.append(expert)
    return normalized


def _topological_steps(steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_id = {step["id"]: step for step in steps}
    emitted: set[str] = set()
    ordered = []
    while len(emitted) < len(steps):
        ready = [
            step for step in steps
            if step["id"] not in emitted
            and all(dep in emitted for dep in step["depends_on"])
        ]
        if not ready:
            raise CognitivePlanError("plan cannot be scheduled (dependency cycle)")
        for step in ready:
            emitted.add(step["id"])
            ordered.append(step)
    return ordered


def build_sgi_blueprint(
    goal: str,
    plan: dict[str, Any],
    experts: list[Expert],
    *,
    approved_step_ids: set[str] | None = None,
) -> dict[str, Any]:
    """Build a deterministic expert-routed blueprint without executing anything.

    Each plan step may optionally declare required_capabilities. A matching
    enabled expert is selected deterministically; missing coverage blocks
    that step instead of silently routing to an unrelated model.
    """
    if not isinstance(goal, str) or not goal.strip() or len(goal) > 2000:
        raise ValueError("goal must be 1 to 2000 characters")
    registry = validate_experts(experts)
    validated = validate_plan(plan, approved_step_ids=approved_step_ids)
    enabled = [e for e in registry if e.enabled]
    scheduled = []
    for step in _topological_steps(validated["steps"]):
        required = step.get("required_capabilities", [])
        if not isinstance(required, list) or any(not isinstance(x, str) for x in required):
            raise ValueError("required_capabilities must be a list of strings")
        candidates = [
            expert for expert in enabled
            if set(required).issubset(set(expert.capabilities))
        ]
        selected = candidates[0] if candidates else None
        needs_approval = step["id"] in validated["approval_missing"]
        scheduled.append({
            **step,
            "required_capabilities": required,
            "expert_id": selected.expert_id if selected else None,
            "provider": selected.provider if selected else None,
            "status": "blocked" if selected is None or needs_approval else "pending",
            "block_reason": (
                "no enabled expert covers required capabilities" if selected is None
                else "human approval required" if needs_approval else None
            ),
        })
    return {
        "architecture": "eleptical-sgi-v1",
        "goal": goal.strip(),
        "steps": scheduled,
        "step_count": len(scheduled),
        "unrouted_steps": [x["id"] for x in scheduled if x["expert_id"] is None],
        "approval_blocked_steps": [x["id"] for x in scheduled if x["block_reason"] == "human approval required"],
        "execution_performed": False,
        "superintelligence_claim": False,
    }


def review_progress(*, review_round: int, max_rounds: int = MAX_REVIEW_ROUNDS,
                    evidence: list[str] | None = None, unresolved_issues: list[str] | None = None) -> dict[str, Any]:
    """Bounded meta-review policy; does not generate critiques or change plans."""
    if isinstance(review_round, bool) or not isinstance(review_round, int) or review_round < 0:
        raise ValueError("review_round must be a non-negative integer")
    if isinstance(max_rounds, bool) or not isinstance(max_rounds, int) or not 1 <= max_rounds <= MAX_REVIEW_ROUNDS:
        raise ValueError("max_rounds must be between 1 and %d" % MAX_REVIEW_ROUNDS)
    evidence = evidence or []
    unresolved_issues = unresolved_issues or []
    if any(not isinstance(x, str) for x in evidence + unresolved_issues):
        raise ValueError("evidence and unresolved issues must be string lists")
    if unresolved_issues and review_round < max_rounds:
        decision = "revise_or_escalate"
    elif unresolved_issues:
        decision = "stop_and_escalate"
    elif evidence:
        decision = "candidate_for_external_verification"
    else:
        decision = "insufficient_evidence"
    return {
        "decision": decision,
        "review_round": review_round,
        "max_rounds": max_rounds,
        "evidence": evidence[:20],
        "unresolved_issues": unresolved_issues[:20],
        "automatically_verified": False,
    }


class SGICheckpointStore:
    """SQLite task checkpoints with strict state transitions and bounded retries."""

    def __init__(self, db_path: str | Path, *, max_retries: int = MAX_RETRIES):
        if isinstance(max_retries, bool) or not isinstance(max_retries, int) or not 0 <= max_retries <= MAX_RETRIES:
            raise ValueError("max_retries must be between 0 and %d" % MAX_RETRIES)
        self.path = Path(db_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.max_retries = max_retries
        with self._connect() as conn:
            conn.execute(
                "CREATE TABLE IF NOT EXISTS sgi_steps ("
                "task_id TEXT NOT NULL, step_id TEXT NOT NULL, state TEXT NOT NULL, "
                "attempts INTEGER NOT NULL DEFAULT 0, payload TEXT NOT NULL, "
                "PRIMARY KEY(task_id, step_id))"
            )

    def _connect(self):
        return sqlite3.connect(str(self.path), timeout=10)

    def initialize(self, task_id: str, blueprint: dict[str, Any]) -> None:
        if not isinstance(task_id, str) or not task_id or len(task_id) > 100:
            raise ValueError("task_id must be 1 to 100 characters")
        if not isinstance(blueprint, dict) or blueprint.get("architecture") != "eleptical-sgi-v1":
            raise ValueError("invalid SGI blueprint")
        with self._connect() as conn:
            for step in blueprint.get("steps", []):
                if step.get("status") == "blocked":
                    state = "blocked"
                else:
                    state = "pending"
                conn.execute(
                    "INSERT OR IGNORE INTO sgi_steps(task_id, step_id, state, attempts, payload) VALUES (?, ?, ?, 0, ?)",
                    (task_id, step["id"], state, json.dumps(step, ensure_ascii=False)),
                )

    def transition(self, task_id: str, step_id: str, new_state: str, *, retry: bool = False) -> dict[str, Any]:
        if new_state not in STEP_STATES:
            raise ValueError("unknown step state")
        with self._connect() as conn:
            row = conn.execute(
                "SELECT state, attempts, payload FROM sgi_steps WHERE task_id=? AND step_id=?",
                (task_id, step_id),
            ).fetchone()
            if row is None:
                raise KeyError("unknown task step")
            old_state, attempts, payload = row
            if new_state not in ALLOWED_TRANSITIONS[old_state]:
                raise ValueError("invalid state transition %s -> %s" % (old_state, new_state))
            if retry:
                if old_state not in {"failed", "blocked"} or new_state != "pending":
                    raise ValueError("retry is allowed only from failed/blocked to pending")
                if attempts >= self.max_retries:
                    raise ValueError("retry budget exhausted")
            if new_state == "running":
                attempts += 1
            conn.execute(
                "UPDATE sgi_steps SET state=?, attempts=? WHERE task_id=? AND step_id=?",
                (new_state, attempts, task_id, step_id),
            )
        return {"task_id": task_id, "step_id": step_id, "state": new_state, "attempts": attempts}

    def snapshot(self, task_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT step_id, state, attempts, payload FROM sgi_steps WHERE task_id=? ORDER BY rowid",
                (task_id,),
            ).fetchall()
        return [
            {"step_id": sid, "state": state, "attempts": attempts, "step": json.loads(payload)}
            for sid, state, attempts, payload in rows
        ]
