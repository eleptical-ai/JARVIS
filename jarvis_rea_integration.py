"""Optional local REA CLI adapter for JARVIS.

REA stays on the machine hosting JARVIS. Commands are fixed/allowlisted, shell
execution is disabled, and only bounded JSON summaries are returned.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

MAX_TARGET_BYTES = 1024 * 1024 * 1024
MAX_OUTPUT_BYTES = 2 * 1024 * 1024
TIMEOUT_SECONDS = 180

# Public REA CLI command names. Never accept a command string from the caller.
COMMANDS = {
    "android_apk": "inspect-android-package",
    "managed_artifact": "inspect-managed-artifact",
    "managed_members": "inspect-managed-members",
    "generic_artifact": "inspect-artifact",
    "javascript_application": "analyze-javascript-application",
    "elf_notes": "inspect-elf-notes",
    "sqlite_database": "inspect-sqlite-database",
}


def _executable() -> str | None:
    configured = os.getenv("JARVIS_REA_CLI", "").strip()
    if configured:
        candidate = Path(configured).expanduser()
        if candidate.is_absolute() and candidate.is_file():
            return str(candidate)
        return None
    return shutil.which("rea")


def status(_: dict | None = None) -> dict:
    executable = _executable()
    if not executable:
        return {
            "available": False,
            "configured": bool(os.getenv("JARVIS_REA_CLI", "").strip()),
            "message": "REA CLI is not installed or JARVIS_REA_CLI points to an invalid file.",
            "setup": "Install the official rea-agents package on this same computer and configure JARVIS_REA_CLI if rea is not on PATH.",
            "execution_location": "local JARVIS host",
        }
    try:
        completed = subprocess.run(
            [executable, "--version"],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=10,
            check=False,
            shell=False,
            close_fds=True,
        )
    except (OSError, subprocess.TimeoutExpired):
        return {"available": False, "message": "REA CLI could not be started.", "execution_location": "local JARVIS host"}
    version = (completed.stdout or completed.stderr).strip()[:300]
    return {
        "available": completed.returncode == 0,
        "version": version,
        "executable_configured": True,
        "execution_location": "local JARVIS host",
        "supported_workflows": sorted(COMMANDS),
        "note": "Availability checks the CLI version only; it does not verify optional providers such as JADX or Ghidra.",
    }


def analyze(args: dict) -> dict:
    workflow = args.get("workflow")
    target = args.get("target")
    if workflow not in COMMANDS:
        raise ValueError("workflow must be one of: " + ", ".join(sorted(COMMANDS)))
    if not isinstance(target, str) or not target.strip() or len(target) > 4096 or "\x00" in target:
        raise ValueError("target must be a non-empty local file or directory path")
    executable = _executable()
    if not executable:
        raise RuntimeError("rea_not_configured: install REA on the JARVIS host and set JARVIS_REA_CLI if needed")

    path = Path(target).expanduser()
    if not path.is_absolute():
        raise ValueError("target must be an absolute local path")
    try:
        resolved = path.resolve(strict=True)
        if not (resolved.is_file() or (workflow == "javascript_application" and resolved.is_dir())):
            raise ValueError("target must be a regular file (or an application directory for JavaScript analysis)")
        if resolved.is_file() and resolved.stat().st_size > MAX_TARGET_BYTES:
            raise ValueError("target exceeds the 1 GiB safety limit")
    except OSError as exc:
        raise ValueError("target does not exist or cannot be accessed") from exc

    command = COMMANDS[workflow]
    argv = [executable, command, str(resolved), "--json"]
    if workflow == "android_apk":
        argv.extend(["--detail", "summary"])
    try:
        completed = subprocess.run(
            argv,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=TIMEOUT_SECONDS,
            check=False,
            shell=False,
            close_fds=True,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("rea_analysis_timeout: analysis exceeded 180 seconds") from exc
    except OSError as exc:
        raise RuntimeError("rea_launch_failed: verify the local REA installation") from exc

    stdout = completed.stdout or ""
    stderr = (completed.stderr or "")[-4000:]
    if len(stdout.encode("utf-8", "replace")) > MAX_OUTPUT_BYTES:
        raise RuntimeError("rea_output_too_large: result exceeded the 2 MiB response limit; use the REA CLI directly to save full Evidence")
    try:
        payload = json.loads(stdout) if stdout.strip() else None
    except json.JSONDecodeError as exc:
        raise RuntimeError("rea_invalid_json_output: " + stderr[-1000:]) from exc
    if completed.returncode != 0:
        diagnostic = payload if isinstance(payload, dict) else {"stderr": stderr[-1000:]}
        return {
            "status": "failed",
            "workflow": workflow,
            "exit_code": completed.returncode,
            "diagnostic": diagnostic,
            "target": str(resolved),
            "executed_target": False,
        }
    return {
        "status": "completed",
        "workflow": workflow,
        "target": str(resolved),
        "analysis_mode": "REA local static analysis",
        "executed_target": False,
        "result": payload,
        "stderr": stderr[-1000:] if stderr else "",
        "limitations": [
            "The analysis runs on the computer hosting JARVIS, not on the user's remote phone or browser.",
            "Optional REA providers and dependencies must be installed separately.",
            "Static analysis does not establish runtime behavior or prove a file is safe.",
        ],
    }
