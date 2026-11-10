"""Eleptical cognitive orchestration primitives (AGI research scaffolding).

This module does not claim AGI. It provides bounded, inspectable planning,
approval gating, dependency validation, and opt-in outcome memory. It never
executes shell commands, browser actions, code, or external tools.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any

MAX_STEPS = 12
MAX_TASK_CHARS = 500
ALLOWED_RISKS = {"low", "medium", "high"}


class CognitivePlanError(ValueError):
    """Raised when a proposed plan is malformed or unsafe."""


def validate_plan(plan: dict[str, Any], *, approved_step_ids: set[str] | None = None) -> dict[str, Any]:
    """Validate a model-proposed plan and report which steps need human approval."""
    if not isinstance(plan, dict) or not isinstance(plan.get("steps"), list):
        raise CognitivePlanError("plan must be an object containing a steps list")
    steps = plan["steps"]
    if not 1 <= len(steps) <= MAX_STEPS:
        raise CognitivePlanError("plan must contain 1 to %d steps" % MAX_STEPS)

    by_id: dict[str, dict[str, Any]] = {}
    for step in steps:
        if not isinstance(step, dict):
            raise CognitivePlanError("each step must be an object")
        step_id, task = step.get("id"), step.get("task")
        if not isinstance(step_id, str) or not step_id or len(step_id) > 40:
            raise CognitivePlanError("each step needs a short non-empty id")
        if step_id in by_id:
            raise CognitivePlanError("duplicate step id: " + step_id)
        if not isinstance(task, str) or not task.strip() or len(task) > MAX_TASK_CHARS:
            raise CognitivePlanError("each step needs a task of 1 to %d characters" % MAX_TASK_CHARS)
        risk = step.get("risk", "medium")
        if risk not in ALLOWED_RISKS:
            raise CognitivePlanError("invalid risk level for step " + step_id)
        deps = step.get("depends_on", [])
        if not isinstance(deps, list) or any(not isinstance(x, str) for x in deps):
            raise CognitivePlanError("depends_on must be a list of step ids")
        capabilities = step.get("required_capabilities", [])
        if not isinstance(capabilities, list) or any(
            not isinstance(x, str) or not x.strip() or len(x) > 60 for x in capabilities
        ):
            raise CognitivePlanError("required_capabilities must be a list of non-empty strings")
        by_id[step_id] = {
            "id": step_id, "task": task.strip(), "risk": risk,
            "depends_on": deps, "required_capabilities": capabilities,
        }

    for step in by_id.values():
        if len(step["depends_on"]) != len(set(step["depends_on"])):
            raise CognitivePlanError("duplicate dependency in step " + step["id"])
        for dep in step["depends_on"]:
            if dep not in by_id:
                raise CognitivePlanError("unknown dependency %s in step %s" % (dep, step["id"]))
            if dep == step["id"]:
                raise CognitivePlanError("step cannot depend on itself")

    # Depth-first cycle detection.
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(step_id: str) -> None:
        if step_id in visiting:
            raise CognitivePlanError("dependency cycle detected")
        if step_id in visited:
            return
        visiting.add(step_id)
        for dep in by_id[step_id]["depends_on"]:
            visit(dep)
        visiting.remove(step_id)
        visited.add(step_id)

    for step_id in by_id:
        visit(step_id)

    approved = approved_step_ids or set()
    if any(not isinstance(x, str) for x in approved):
        raise CognitivePlanError("approved_step_ids must contain strings")
    needs_approval = [s["id"] for s in by_id.values() if s["risk"] in {"medium", "high"}]
    missing_approval = [step_id for step_id in needs_approval if step_id not in approved]
    return {
        "valid": True,
        "steps": list(by_id.values()),
        "step_count": len(by_id),
        "approval_required": needs_approval,
        "approval_missing": missing_approval,
        "ready_for_supervised_execution": not missing_approval,
        "execution_performed": False,
    }


def evaluate_result(*, expected: str, observed: str, evidence: list[str] | None = None) -> dict[str, Any]:
    """Create an auditable comparison record; no self-certification of success."""
    if not isinstance(expected, str) or not expected.strip():
        raise ValueError("expected must be non-empty text")
    if not isinstance(observed, str) or not observed.strip():
        raise ValueError("observed must be non-empty text")
    refs = evidence or []
    if not isinstance(refs, list) or any(not isinstance(x, str) for x in refs):
        raise ValueError("evidence must be a list of strings")
    return {
        "expected": expected[:2000],
        "observed": observed[:2000],
        "evidence": refs[:20],
        "status": "needs_human_review",
        "automatically_verified": False,
    }


def remember_outcome(db_path: str | Path, *, task: str, outcome: str, consent: bool = False) -> str:
    """Persist an outcome only after explicit caller consent; returns content hash."""
    if consent is not True:
        raise PermissionError("explicit consent=True is required before storing memory")
    if not isinstance(task, str) or not task.strip() or not isinstance(outcome, str) or not outcome.strip():
        raise ValueError("task and outcome must be non-empty strings")
    digest = hashlib.sha256((task + "\0" + outcome).encode("utf-8")).hexdigest()
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(str(path)) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS eleptical_outcomes ("
            "content_hash TEXT PRIMARY KEY, task TEXT NOT NULL, outcome TEXT NOT NULL)"
        )
        conn.execute(
            "INSERT OR IGNORE INTO eleptical_outcomes(content_hash, task, outcome) VALUES (?, ?, ?)",
            (digest, task[:2000], outcome[:4000]),
        )
    return digest


def recall_outcomes(db_path: str | Path, *, limit: int = 10) -> list[dict[str, str]]:
    """Return locally stored outcomes; callers must decide whether they are relevant."""
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100")
    path = Path(db_path)
    if not path.is_file():
        return []
    with sqlite3.connect(str(path)) as conn:
        try:
            rows = conn.execute(
                "SELECT content_hash, task, outcome FROM eleptical_outcomes ORDER BY rowid DESC LIMIT ?",
                (limit,),
            ).fetchall()
        except sqlite3.OperationalError:
            return []
    return [{"content_hash": h, "task": t, "outcome": o} for h, t, o in rows]
