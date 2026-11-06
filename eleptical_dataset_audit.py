"""Audit and split a reviewed prompt/response JSONL dataset for Eleptical.

This tool never scrapes the web, invents answers, or treats raw repository docs as
instruction examples. Input must be human-reviewed JSONL with prompt/response and
a provenance/license record for each item. It creates deterministic train/eval
files and a report; it does not train weights.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path

MAX_SOURCE_BYTES = 50 * 1024 * 1024
MAX_LINE_BYTES = 80_000
MAX_EXAMPLES = 50_000
MAX_ERRORS_REPORTED = 20
MAX_PROVENANCE_CHARS = 512
MAX_LICENSE_CHARS = 256
MAX_PROVENANCE_LICENSE_RECORDS = 1_000


def audit_split(source: Path, output_dir: Path, *, eval_fraction: float = 0.1, seed: int = 42, min_examples: int = 10) -> dict:
    if not 0.05 <= eval_fraction <= 0.3:
        raise ValueError("eval_fraction must be between 0.05 and 0.30")
    if isinstance(min_examples, bool) or not isinstance(min_examples, int) or not 1 <= min_examples <= MAX_EXAMPLES:
        raise ValueError(f"min_examples must be between 1 and {MAX_EXAMPLES}")

    source = Path(source)
    output_dir = Path(output_dir)
    if not source.is_file():
        raise ValueError("Dataset source must be an existing regular file")
    if source.stat().st_size > MAX_SOURCE_BYTES:
        raise ValueError(f"Dataset exceeds the {MAX_SOURCE_BYTES}-byte limit")

    source_resolved = source.resolve()
    output_root = output_dir.resolve()
    output_names = ("train.jsonl", "eval.jsonl", "audit-report.json")
    if any((output_root / name).resolve() == source_resolved for name in output_names):
        raise ValueError("Output paths must not overwrite the source dataset")

    rows, seen, duplicates = [], {}, 0
    errors, error_count = [], 0
    provenance_records = []
    provenance_seen = set()
    provenance_truncated = False
    reviewed_source_rows = 0

    def record_error(line_no: int, code: str) -> None:
        nonlocal error_count
        error_count += 1
        if len(errors) < MAX_ERRORS_REPORTED:
            errors.append({"line": line_no, "error": code})

    total_bytes = 0
    with source.open("rb") as stream:
        line_no = 0
        while True:
            raw_line = stream.readline(MAX_LINE_BYTES + 1)
            if not raw_line:
                break
            line_no += 1
            total_bytes += len(raw_line)
            if total_bytes > MAX_SOURCE_BYTES:
                raise ValueError(f"Dataset exceeds the {MAX_SOURCE_BYTES}-byte limit while reading")

            if len(raw_line) > MAX_LINE_BYTES:
                record_error(line_no, "line_too_long")
                # Drain an oversized line in small chunks so a single malicious
                # record cannot allocate unbounded memory or count as many rows.
                while raw_line and not raw_line.endswith(b"\n"):
                    raw_line = stream.readline(8192)
                    total_bytes += len(raw_line)
                    if total_bytes > MAX_SOURCE_BYTES:
                        raise ValueError(f"Dataset exceeds the {MAX_SOURCE_BYTES}-byte limit while reading")
                continue

            try:
                line = raw_line.decode("utf-8")
            except UnicodeDecodeError:
                record_error(line_no, "invalid_utf8")
                continue
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                record_error(line_no, "invalid_json")
                continue
            if not isinstance(item, dict):
                record_error(line_no, "not_object")
                continue

            prompt, response = item.get("prompt"), item.get("response")
            provenance = item.get("provenance")
            license_name = item.get("license")
            if not isinstance(prompt, str) or not prompt.strip() or not isinstance(response, str) or not response.strip():
                record_error(line_no, "missing_prompt_or_response")
                continue
            if len(prompt) > 8000 or len(response) > 8000:
                record_error(line_no, "text_too_long")
                continue
            if not isinstance(provenance, str) or not provenance.strip() or not isinstance(license_name, str) or not license_name.strip():
                record_error(line_no, "missing_provenance_or_license")
                continue
            if len(provenance) > MAX_PROVENANCE_CHARS or len(license_name) > MAX_LICENSE_CHARS:
                record_error(line_no, "provenance_or_license_too_long")
                continue

            reviewed_source_rows += 1
            provenance_pair = (provenance.strip(), license_name.strip())
            if provenance_pair not in provenance_seen:
                if len(provenance_records) < MAX_PROVENANCE_LICENSE_RECORDS:
                    provenance_seen.add(provenance_pair)
                    provenance_records.append({"provenance": provenance_pair[0], "license": provenance_pair[1]})
                else:
                    provenance_truncated = True

            canonical = json.dumps([prompt.strip(), response.strip()], ensure_ascii=False, separators=(",", ":"))
            digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
            if digest in seen:
                duplicates += 1
                if seen[digest] != license_name.strip():
                    record_error(line_no, "duplicate_prompt_response_has_conflicting_license")
                continue
            if len(rows) >= MAX_EXAMPLES:
                raise ValueError(f"Dataset exceeds the {MAX_EXAMPLES}-unique-example limit")
            seen[digest] = license_name.strip()
            rows.append({
                "messages": [
                    {"role": "user", "content": prompt.strip()},
                    {"role": "assistant", "content": response.strip()},
                ],
                "provenance": provenance.strip(),
                "license": license_name.strip(),
                "source_line": line_no,
            })

    if error_count:
        raise ValueError(
            f"Dataset audit found {error_count} invalid rows; "
            f"first errors (maximum {MAX_ERRORS_REPORTED} shown): {errors}"
        )
    if len(rows) < min_examples:
        raise ValueError(f"Need at least {min_examples} unique reviewed examples; found {len(rows)}")

    # Keep identical/near-identical prompts in one partition to prevent evaluation leakage.
    # Normalize whitespace and case for grouping, but preserve the original prompt text.
    prompt_groups = {}
    for row in rows:
        prompt = row["messages"][0]["content"]
        prompt_key = " ".join(prompt.casefold().split())
        prompt_groups.setdefault(prompt_key, []).append(row)
    groups = list(prompt_groups.values())
    if len(groups) < 2:
        raise ValueError("Need at least two distinct prompts to create leakage-safe train/evaluation splits")
    rng = random.Random(seed)
    rng.shuffle(groups)
    eval_group_count = max(1, min(len(groups) - 1, round(len(groups) * eval_fraction)))
    eval_rows = [row for group in groups[:eval_group_count] for row in group]
    train_rows = [row for group in groups[eval_group_count:] for row in group]

    output_dir.mkdir(parents=True, exist_ok=True)
    for name, subset in (("train.jsonl", train_rows), ("eval.jsonl", eval_rows)):
        with (output_dir / name).open("w", encoding="utf-8") as stream:
            for row in subset:
                stream.write(json.dumps({"messages": row["messages"]}, ensure_ascii=False) + "\n")
    report = {
        "source_file": source.name,
        "source_bytes": total_bytes,
        "unique_examples": len(rows),
        "unique_prompt_groups": len(groups),
        "duplicate_examples_removed": duplicates,
        "train_examples": len(train_rows),
        "eval_examples": len(eval_rows),
        "eval_fraction_requested": eval_fraction,
        "random_seed": seed,
        "provenance_license_records": provenance_records,
        "provenance_license_records_truncated": provenance_truncated,
        "provenance_license_scope": "all validated source rows, including exact prompt/response duplicates",
        "provenance_license_examples": len(rows),
        "reviewed_source_rows": reviewed_source_rows,
        "limits": {
            "source_bytes": MAX_SOURCE_BYTES,
            "line_bytes": MAX_LINE_BYTES,
            "unique_examples": MAX_EXAMPLES,
            "provenance_records_in_report": MAX_PROVENANCE_LICENSE_RECORDS,
        },
        "split_strategy": "deterministic prompt-group split; normalized duplicate prompts never cross train/eval",
        "warning": "Human review of factuality, safety, privacy, attribution, and license compatibility remains required. This audit does not establish legal permission or answer quality.",
    }
    (output_dir / "audit-report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output-dir", type=Path, default=Path("data/eleptical-audited"))
    parser.add_argument("--eval-fraction", type=float, default=0.1)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--min-examples", type=int, default=10)
    args = parser.parse_args()
    report = audit_split(args.source, args.output_dir, eval_fraction=args.eval_fraction, seed=args.seed, min_examples=args.min_examples)
    print(json.dumps({k: v for k, v in report.items() if k != "provenance_license_records"}, indent=2))


if __name__ == "__main__":
    main()
