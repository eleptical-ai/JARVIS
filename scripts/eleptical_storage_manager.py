#!/usr/bin/env python3
"""Create and audit the local Eleptical cloud-sync folder structure.

This tool only works with a local folder (for example, a folder synchronized by
the official TeraBox desktop client). It does not log in to TeraBox, upload,
download, delete, or modify existing files.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from datetime import datetime, timezone

FOLDERS = (
    "01_Model",
    "02_Training/01_Training_Logs",
    "02_Training/02_Training_Configs",
    "02_Training/03_Training_Runs",
    "02_Training/04_Model_Experiments",
    "02_Training/05_Training_Reports",
    "03_Datasets",
    "04_Checkpoints",
    "05_Research",
    "06_JARVIS",
    "07_Backups",
    "08_Evaluation",
)

def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path.home() / "ELEPTICAL_AI",
        help="ELEPTICAL_AI directory; point this to the TeraBox-synced folder if available",
    )
    parser.add_argument("--dry-run", action="store_true", help="show folders without creating them")
    parser.add_argument("--inventory", action="store_true", help="write a SHA-256 inventory report")
    args = parser.parse_args()

    root = args.root.expanduser().resolve()
    if root.name.casefold() != "eleptical_ai":
        parser.error("The selected root folder must be named ELEPTICAL_AI.")
    if root == Path(root.anchor):
        parser.error("Refusing to use a filesystem root as the project folder.")

    print(f"Eleptical storage root: {root}")
    for relative in FOLDERS:
        target = root / relative
        if args.dry_run:
            print(f"[PLAN] {target}")
            continue
        target.mkdir(parents=True, exist_ok=True)
        print(f"[OK]   {target}")

    if args.dry_run:
        return 0

    if args.inventory:
        entries = []
        for current, dirs, files in os.walk(root, followlinks=False):
            dirs[:] = [name for name in dirs if not (Path(current) / name).is_symlink()]
            for name in files:
                path = Path(current) / name
                if path.is_symlink():
                    continue
                try:
                    stat = path.stat()
                    entries.append({
                        "path": str(path.relative_to(root)).replace(os.sep, "/"),
                        "size_bytes": stat.st_size,
                        "sha256": sha256_file(path),
                    })
                except OSError as exc:
                    entries.append({
                        "path": str(path.relative_to(root)).replace(os.sep, "/"),
                        "error": str(exc),
                    })
        report = {
            "schema_version": 1,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "root": str(root),
            "file_count": len(entries),
            "files": entries,
        }
        report_path = root / "08_Evaluation" / "storage_inventory.json"
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(f"[REPORT] {report_path}")

    print("Done. Existing files were not deleted or overwritten.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
