"""Audit and split a reviewed prompt/response JSONL dataset for Eleptical.

This tool never scrapes the web, invents answers, or treats raw repository docs as
instruction examples. Input must be human-reviewed JSONL with prompt/response and
a provenance/license record for each item. It creates deterministic train/eval
files and a report; it does not train weights.
"""
from __future__ import annotations
import argparse, hashlib, json, random
from pathlib import Path

def audit_split(source: Path, output_dir: Path, *, eval_fraction: float = 0.1, seed: int = 42, min_examples: int = 10) -> dict:
    if not 0.05 <= eval_fraction <= 0.3:
        raise ValueError("eval_fraction must be between 0.05 and 0.30")
    rows, seen, duplicates, errors = [], set(), 0, []
    with source.open(encoding="utf-8") as stream:
        for line_no, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                errors.append({"line": line_no, "error": "invalid_json"})
                continue
            if not isinstance(item, dict):
                errors.append({"line": line_no, "error": "not_object"})
                continue
            prompt, response = item.get("prompt"), item.get("response")
            provenance = item.get("provenance")
            license_name = item.get("license")
            if not isinstance(prompt, str) or not prompt.strip() or not isinstance(response, str) or not response.strip():
                errors.append({"line": line_no, "error": "missing_prompt_or_response"})
                continue
            if len(prompt) > 8000 or len(response) > 8000:
                errors.append({"line": line_no, "error": "text_too_long"})
                continue
            if not isinstance(provenance, str) or not provenance.strip() or not isinstance(license_name, str) or not license_name.strip():
                errors.append({"line": line_no, "error": "missing_provenance_or_license"})
                continue
            canonical = json.dumps([prompt.strip(), response.strip()], ensure_ascii=False, separators=(",", ":"))
            digest = hashlib.sha256(canonical.encode()).hexdigest()
            if digest in seen:
                duplicates += 1
                continue
            seen.add(digest)
            rows.append({
                "messages": [
                    {"role": "user", "content": prompt.strip()},
                    {"role": "assistant", "content": response.strip()},
                ],
                "provenance": provenance.strip(),
                "license": license_name.strip(),
                "source_line": line_no,
            })
    if errors:
        raise ValueError(f"Dataset audit found {len(errors)} invalid rows; first errors: {errors[:10]}")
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
        "unique_examples": len(rows),
        "unique_prompt_groups": len(groups),
        "duplicate_examples_removed": duplicates,
        "train_examples": len(train_rows),
        "eval_examples": len(eval_rows),
        "eval_fraction_requested": eval_fraction,
        "random_seed": seed,
        "provenance_license_records": [
            {"provenance": row["provenance"], "license": row["license"]} for row in rows
        ],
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
