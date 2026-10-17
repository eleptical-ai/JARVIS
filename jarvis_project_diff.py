"""Read-only comparison of two local JARVIS project copies."""
import argparse
import hashlib
import json
from pathlib import Path

IGNORED = {".git", ".venv", "venv", "__pycache__", "node_modules", "dist", "build", ".pytest_cache"}
MAX_FILE_BYTES = 20 * 1024 * 1024


def snapshot(root):
    base = Path(root).expanduser().resolve()
    if not base.is_dir():
        raise ValueError(f"Not a directory: {base}")
    files, skipped = {}, []
    for path in sorted(base.rglob("*")):
        rel = path.relative_to(base)
        if any(part in IGNORED for part in rel.parts) or not path.is_file():
            continue
        try:
            size = path.stat().st_size
            if size > MAX_FILE_BYTES:
                skipped.append(rel.as_posix())
                continue
            digest = hashlib.sha256()
            with path.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
            files[rel.as_posix()] = {"sha256": digest.hexdigest(), "size_bytes": size}
        except OSError:
            skipped.append(rel.as_posix())
    return {"files": files, "skipped": skipped}


def compare_snapshots(before, after):
    old, new = before["files"], after["files"]
    a, b = set(old), set(new)
    changed = sorted(p for p in a & b if old[p]["sha256"] != new[p]["sha256"])
    added, removed = sorted(b - a), sorted(a - b)
    return {"status": "changes_found" if added or removed or changed else "no_changes",
            "added": added, "changed": changed, "removed": removed,
            "counts": {"added": len(added), "changed": len(changed), "removed": len(removed)},
            "skipped_files": sorted(set(before["skipped"] + after["skipped"]))}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Compare project folders without modifying them.")
    parser.add_argument("before")
    parser.add_argument("after")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        result = compare_snapshots(snapshot(args.before), snapshot(args.after))
    except ValueError as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("JARVIS project comparison:", result["status"])
        for key in ("added", "changed", "removed"):
            print(f"\n{key.title()} ({len(result[key])})")
            for item in result[key]:
                print("  " + item)
        if result["skipped_files"]:
            print("\nSkipped files:", len(result["skipped_files"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
