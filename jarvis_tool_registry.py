#!/usr/bin/env python3
"""JARVIS safe, dependency-free tool registry.

Only tools explicitly registered here can run. No shell, arbitrary Python,
filesystem mutation, browser control, or operating-system actions are exposed.
"""
from __future__ import annotations

import ast
import datetime as dt
import json
import math
import re
from urllib.parse import urlsplit

MAX_INPUT = 8_000


def _calculator(args: dict) -> dict:
    expr = args.get("expression", "")
    if not isinstance(expr, str) or not expr.strip() or len(expr) > 200:
        raise ValueError("expression must be 1-200 characters")
    tree = ast.parse(expr, mode="eval")
    allowed = (ast.Expression, ast.Constant, ast.UnaryOp, ast.UAdd, ast.USub,
               ast.BinOp, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv,
               ast.Mod, ast.Pow, ast.Load)
    for node in ast.walk(tree):
        if not isinstance(node, allowed):
            raise ValueError("unsupported expression")
        if isinstance(node, ast.Constant):
            if not isinstance(node.value, (int, float)) or isinstance(node.value, bool):
                raise ValueError("numbers only")
            if not math.isfinite(node.value):
                raise ValueError("finite numbers only")
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):
            if not isinstance(node.right, ast.Constant) or not isinstance(node.right.value, (int, float)) or abs(node.right.value) > 100:
                raise ValueError("exponent magnitude is limited to 100")
    result = eval(compile(tree, "<jarvis-calculator>", "eval"), {"__builtins__": {}}, {})
    if isinstance(result, (int, float)) and (not math.isfinite(result) or abs(result) > 10**100):
        raise ValueError("result magnitude is too large")
    return {"expression": expr, "result": result}


def _date_time(_: dict) -> dict:
    now = dt.datetime.now().astimezone()
    return {"iso": now.isoformat(), "date": now.strftime("%A, %d %B %Y"),
            "time": now.strftime("%I:%M:%S %p"), "timezone": str(now.tzinfo)}


def _text_stats(args: dict) -> dict:
    value = args.get("text", "")
    if not isinstance(value, str) or len(value) > MAX_INPUT:
        raise ValueError("text must be a string of at most 8000 characters")
    words = re.findall(r"\b[\w'-]+\b", value, flags=re.UNICODE)
    return {"characters": len(value), "characters_without_spaces": len(re.sub(r"\s", "", value)),
            "words": len(words), "lines": 0 if not value else len(value.splitlines()),
            "sentences_approx": len(re.findall(r"[.!?]+(?:\s|$)", value))}


def _json_format(args: dict) -> dict:
    raw = args.get("json", "")
    if not isinstance(raw, str) or len(raw) > MAX_INPUT:
        raise ValueError("json must be a string of at most 8000 characters")
    value = json.loads(raw)
    return {"valid": True, "formatted": json.dumps(value, ensure_ascii=False, indent=2)}


def _unit_convert(args: dict) -> dict:
    value = args.get("value")
    source = args.get("from")
    target = args.get("to")
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("value must be a finite number")
    units = {
        "mm": ("length", 0.001), "cm": ("length", 0.01), "m": ("length", 1.0),
        "km": ("length", 1000.0), "in": ("length", 0.0254), "ft": ("length", 0.3048),
        "g": ("mass", 0.001), "kg": ("mass", 1.0), "lb": ("mass", 0.45359237),
        "mg": ("mass", 0.000001), "ml": ("volume", 0.001), "l": ("volume", 1.0),
        "sec": ("time", 1.0), "min": ("time", 60.0), "hr": ("time", 3600.0),
    }
    if source not in units or target not in units:
        raise ValueError("supported units: mm, cm, m, km, in, ft, mg, g, kg, lb, ml, l, sec, min, hr")
    if units[source][0] != units[target][0]:
        raise ValueError("units must belong to the same dimension")
    converted = value * units[source][1] / units[target][1]
    return {"value": value, "from": source, "to": target, "converted": converted}


def _text_hash(args: dict) -> dict:
    import hashlib
    value = args.get("text", "")
    if not isinstance(value, str) or len(value) > MAX_INPUT:
        raise ValueError("text must be a string of at most 8000 characters")
    raw = value.encode("utf-8")
    return {"algorithm": "sha256", "hex": hashlib.sha256(raw).hexdigest()}


def _url_validate(args: dict) -> dict:
    raw = args.get("url", "")
    if not isinstance(raw, str) or len(raw) > 2048:
        raise ValueError("url must be a string of at most 2048 characters")
    parsed = urlsplit(raw)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("only absolute http/https URLs are accepted")
    if parsed.username or parsed.password:
        raise ValueError("URLs containing credentials are not accepted")
    return {"valid": True, "scheme": parsed.scheme, "host": parsed.hostname,
            "port": parsed.port, "path": parsed.path or "/"}


_TOOLS = {
    "calculator": {"description": "Evaluate a bounded arithmetic expression", "input": {"expression": "string"}, "run": _calculator},
    "date_time": {"description": "Return the server's local date, time, and timezone", "input": {}, "run": _date_time},
    "text_stats": {"description": "Count characters, words, lines, and approximate sentences", "input": {"text": "string"}, "run": _text_stats},
    "json_format": {"description": "Validate and pretty-print JSON text", "input": {"json": "string"}, "run": _json_format},
    "unit_convert": {"description": "Convert supported length, mass, volume, and time units", "input": {"value": "number", "from": "unit", "to": "unit"}, "run": _unit_convert},
    "text_sha256": {"description": "Calculate SHA-256 for supplied text", "input": {"text": "string"}, "run": _text_hash},
    "url_validate": {"description": "Validate and parse an HTTP(S) URL without making a network request", "input": {"url": "string"}, "run": _url_validate},
}


def list_tools() -> list[dict]:
    return [{"name": name, "description": item["description"], "input": item["input"]}
            for name, item in _TOOLS.items()]


def run_tool(name: str, args: dict | None = None) -> dict:
    if not isinstance(name, str) or name not in _TOOLS:
        raise KeyError("tool_not_found")
    if args is None:
        args = {}
    if not isinstance(args, dict):
        raise ValueError("tool arguments must be a JSON object")
    result = _TOOLS[name]["run"](args)
    return {"tool": name, "status": "completed", "result": result}
