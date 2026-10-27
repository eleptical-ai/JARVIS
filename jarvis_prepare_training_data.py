"""Prepare a reviewed JSONL dataset for optional JARVIS supervised fine-tuning.

No user chats are collected. Input must be an explicit local JSONL file containing
{"prompt": "...", "response": "..."} records. The script validates and exports
messages in a common chat format; it does not train weights by itself.
"""
import argparse
import json
from pathlib import Path

MAX_LINE_CHARS = 20000
MAX_EXAMPLES = 50000

def convert(source: Path, destination: Path, *, max_examples: int = MAX_EXAMPLES) -> int:
    count = 0
    destination.parent.mkdir(parents=True, exist_ok=True)
    with source.open("r", encoding="utf-8") as inp, destination.open("w", encoding="utf-8") as out:
        for line_no, line in enumerate(inp, 1):
            if not line.strip():
                continue
            if len(line) > MAX_LINE_CHARS:
                raise ValueError(f"line {line_no} exceeds the {MAX_LINE_CHARS}-character limit")
            try:
                item = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"line {line_no} is not valid JSON") from exc
            if not isinstance(item, dict):
                raise ValueError(f"line {line_no} must be a JSON object")
            prompt, response = item.get("prompt"), item.get("response")
            if not isinstance(prompt, str) or not prompt.strip():
                raise ValueError(f"line {line_no} needs a non-empty prompt")
            if not isinstance(response, str) or not response.strip():
                raise ValueError(f"line {line_no} needs a non-empty response")
            if len(prompt) > 8000 or len(response) > 8000:
                raise ValueError(f"line {line_no} prompt/response exceeds 8000 characters")
            if count >= max_examples:
                raise ValueError(f"dataset exceeds the {max_examples}-example limit")
            record = {"messages": [
                {"role": "user", "content": prompt.strip()},
                {"role": "assistant", "content": response.strip()},
            ]}
            out.write(json.dumps(record, ensure_ascii=False) + "\n")
            count += 1
    if count == 0:
        destination.unlink(missing_ok=True)
        raise ValueError("dataset contains no examples")
    return count

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="explicit local JSONL file with prompt/response fields")
    parser.add_argument("output", type=Path, help="output chat-format JSONL file")
    args = parser.parse_args()
    print(f"Validated and converted {convert(args.input, args.output)} examples.")
    print("This is dataset preparation only; it does not train or modify model weights.")

if __name__ == "__main__":
    main()
