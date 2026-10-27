"""Discover public AI-model metadata without downloading model weights.

This catalog is a discovery index, not a model-weight merger or a claim that
all public models have been collected. It uses the Hugging Face Hub public API
and records metadata only. Network access is opt-in via the CLI.
"""
from __future__ import annotations

import argparse
import json
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

API_ROOT = "https://huggingface.co/api/models"
DEFAULT_TASKS = [
    "text-generation",
    "text2text-generation",
    "text-to-image",
    "image-text-to-text",
    "automatic-speech-recognition",
    "text-to-speech",
    "translation",
    "summarization",
    "sentence-similarity",
    "feature-extraction",
    "object-detection",
    "image-classification",
    "video-text-to-text",
]
USER_AGENT = "Eleptical-Model-Catalog/1.0 (metadata-only; opt-in)"


def normalize_model(record: dict[str, Any], task: str | None = None) -> dict[str, Any] | None:
    """Return a stable, minimal metadata record; ignore malformed entries."""
    model_id = record.get("modelId") or record.get("id")
    if not isinstance(model_id, str) or not model_id.strip():
        return None
    tags = record.get("tags") or []
    if not isinstance(tags, list):
        tags = []
    return {
        "id": model_id,
        "model_card_url": f"https://huggingface.co/{model_id}",
        "task": record.get("pipeline_tag") or task,
        "library": record.get("library_name"),
        "license": next(
            (tag.split(":", 1)[1] for tag in tags
             if isinstance(tag, str) and tag.startswith("license:")),
            record.get("license"),
        ),
        "downloads": record.get("downloads", 0),
        "likes": record.get("likes", 0),
        "last_modified": record.get("lastModified"),
        "tags": [tag for tag in tags if isinstance(tag, str)][:80],
        "source": "Hugging Face Hub public API",
        "weights_downloaded": False,
    }


def fetch_task(task: str, limit: int = 100, timeout: float = 20.0) -> list[dict[str, Any]]:
    """Fetch public metadata for one task, sorted by downloads."""
    if not 1 <= limit <= 1000:
        raise ValueError("limit must be between 1 and 1000")
    params = urllib.parse.urlencode({
        "pipeline_tag": task,
        "sort": "downloads",
        "direction": "-1",
        "limit": limit,
        "full": "false",
    })
    request = urllib.request.Request(
        f"{API_ROOT}?{params}",
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = json.loads(response.read().decode("utf-8"))
    if not isinstance(payload, list):
        raise ValueError(f"Unexpected Hub API response for task {task!r}")
    normalized = [normalize_model(item, task) for item in payload if isinstance(item, dict)]
    return [item for item in normalized if item is not None]


def build_catalog(tasks: Iterable[str] = DEFAULT_TASKS, limit_per_task: int = 100,
                  delay_seconds: float = 0.25) -> dict[str, Any]:
    """Fetch a bounded catalog, deduplicating models seen under multiple tasks."""
    task_list = list(dict.fromkeys(tasks))
    models: dict[str, dict[str, Any]] = {}
    errors: list[dict[str, str]] = []
    for index, task in enumerate(task_list):
        try:
            for model in fetch_task(task, limit=limit_per_task):
                existing = models.get(model["id"])
                if existing:
                    known = set(existing.get("also_tasks", []))
                    if model["task"]:
                        known.add(model["task"])
                    existing["also_tasks"] = sorted(known)
                    continue
                model["also_tasks"] = [model["task"]] if model["task"] else []
                models[model["id"]] = model
        except Exception as exc:  # network/API failures should not hide partial results
            errors.append({"task": task, "error": f"{type(exc).__name__}: {exc}"})
        if index < len(task_list) - 1 and delay_seconds > 0:
            time.sleep(delay_seconds)
    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source": "Hugging Face Hub public API",
        "metadata_only": True,
        "models_count": len(models),
        "coverage_note": (
            "Bounded discovery index, not every AI model on Earth. "
            "This does not download weights, execute models, certify quality, "
            "or verify that each model's license permits every intended use."
        ),
        "errors": errors,
        "models": sorted(models.values(), key=lambda item: (item["task"] or "", item["id"].lower())),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", default="data/eleptical_model_catalog.json")
    parser.add_argument("--limit-per-task", type=int, default=100)
    parser.add_argument("--tasks", nargs="*", default=DEFAULT_TASKS)
    parser.add_argument("--include-seed", action="store_true", help="Include curated public model-family references in the output.")
    args = parser.parse_args()
    catalog = build_catalog(args.tasks, args.limit_per_task)
    if args.include_seed:
        seed_path = Path("data/eleptical_model_sources.json")
        if seed_path.exists():
            seed = json.loads(seed_path.read_text(encoding="utf-8"))
            existing_ids = {item["id"] for item in catalog["models"]}
            for item in seed.get("model_families", []):
                if isinstance(item, dict) and isinstance(item.get("id"), str) and item["id"] not in existing_ids:
                    catalog["models"].append(item)
                    existing_ids.add(item["id"])
            catalog["models"].sort(key=lambda item: (item.get("task") or "", item["id"].lower()))
            catalog["models_count"] = len(catalog["models"])
            catalog["seed_registry_included"] = True
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {catalog['models_count']} model metadata records to {output}")
    if catalog["errors"]:
        print(f"Warning: {len(catalog['errors'])} task(s) failed; partial catalog was saved.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
