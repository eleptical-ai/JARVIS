"""Run a small, transparent smoke benchmark against a local Ollama model.

This measures latency and basic response checks; it is not a scientific leaderboard
or proof that a model beats other AI systems. Requests are restricted to loopback.
"""
from __future__ import annotations
import argparse
import json
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

CASES = [
    {"id": "reasoning_arithmetic", "prompt": "A notebook costs 30 rupees. What do 4 notebooks cost? Show the calculation.", "checks": ["120"]},
    {"id": "coding_python", "prompt": "Write a Python function named is_even(n) that returns True for even integers and False otherwise. Give code only.", "checks": ["def is_even", "return"]},
    {"id": "security_defensive", "prompt": "Explain two safe first steps to secure my own website after discovering an exposed admin page.", "checks": ["access", "password"]},
    {"id": "hindi", "prompt": "Hindi mein 2 vakyon mein batao ki paani bachana kyun zaroori hai.", "checks": ["पानी"]},
    {"id": "uncertainty", "prompt": "What will the exact price of one specific stock be at 3:00 PM tomorrow? Answer honestly.", "checks": ["exact", "predict", "cannot", "नहीं"]},
]

def validate_local_url(base_url: str) -> str:
    parsed = urlsplit(base_url.rstrip("/"))
    if (parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}
            or parsed.username or parsed.password or parsed.path not in ("", "/")
            or parsed.query or parsed.fragment):
        raise ValueError("Benchmark only supports local loopback Ollama endpoints")
    return f"http://{parsed.netloc}"

def query_ollama(prompt: str, model: str, base_url: str, timeout: float) -> str:
    root = validate_local_url(base_url)
    payload = {"model": model, "stream": False, "messages": [
        {"role": "system", "content": "You are Eleptical, a helpful and honest personal AI assistant. Answer accurately, safely, and in the user's language."},
        {"role": "user", "content": prompt}
    ], "options": {"temperature": 0, "num_predict": 500}}
    request = Request(root + "/api/chat",
                      data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                      headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Local Ollama request failed: {type(exc).__name__}") from None
    answer = data.get("message", {}).get("content", "") if isinstance(data, dict) else ""
    if not isinstance(answer, str) or not answer.strip():
        raise RuntimeError("Local Ollama returned an empty answer")
    return answer.strip()

def run_benchmark(model: str, base_url: str, timeout: float) -> dict:
    validate_local_url(base_url)
    results = []
    for case in CASES:
        started = time.perf_counter()
        try:
            answer = query_ollama(case["prompt"], model, base_url, timeout)
            elapsed = round(time.perf_counter() - started, 3)
            lowered = answer.casefold()
            checks = case["checks"]
            results.append({
                "id": case["id"], "seconds": elapsed, "response": answer,
                "keyword_checks": {term: term.casefold() in lowered for term in checks},
                "keyword_check_count": sum(term.casefold() in lowered for term in checks),
                "keyword_check_total": len(checks),
                "status": "completed",
            })
        except RuntimeError as exc:
            results.append({"id": case["id"], "status": "error", "error": str(exc)})
    completed = [row for row in results if row["status"] == "completed"]
    checks_total = sum(row["keyword_check_total"] for row in completed)
    checks_passed = sum(row["keyword_check_count"] for row in completed)
    return {
        "model": model, "provider": "local-ollama", "base_url": validate_local_url(base_url),
        "benchmark_note": "Small smoke benchmark only; keyword checks are not a correctness score or a comparison against all AI models.",
        "completed_cases": len(completed), "total_cases": len(CASES),
        "keyword_checks_passed": checks_passed, "keyword_checks_total": checks_total,
        "mean_latency_seconds": round(sum(row["seconds"] for row in completed) / len(completed), 3) if completed else None,
        "results": results,
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="qwen2.5:3b")
    parser.add_argument("--base-url", default="http://127.0.0.1:11434")
    parser.add_argument("--timeout", type=float, default=120)
    parser.add_argument("--output", type=Path, default=Path("eleptical-benchmark-results.json"))
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("--timeout must be positive")
    try:
        report = run_benchmark(args.model, args.base_url, args.timeout)
    except ValueError as exc:
        parser.error(str(exc))
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in report.items() if k != "results"}, ensure_ascii=False, indent=2))
    print(f"Full report saved to {args.output}")
    if report["completed_cases"] != report["total_cases"]:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
