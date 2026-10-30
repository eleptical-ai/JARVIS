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
    try:
        tree = ast.parse(expr, mode="eval")
    except (SyntaxError, RecursionError, MemoryError) as exc:
        raise ValueError("invalid expression") from exc
    if sum(1 for _ in ast.walk(tree)) > 100:
        raise ValueError("expression is too complex")

    max_bits = 4096
    binary_ops = {
        ast.Add: lambda x, y: x + y,
        ast.Sub: lambda x, y: x - y,
        ast.Mult: lambda x, y: x * y,
        ast.Div: lambda x, y: x / y,
        ast.FloorDiv: lambda x, y: x // y,
        ast.Mod: lambda x, y: x % y,
    }

    def bounded(value):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("numbers only")
        if isinstance(value, int) and value.bit_length() > max_bits:
            raise ValueError("result magnitude is too large")
        if isinstance(value, float) and (not math.isfinite(value) or abs(value) > 1e300):
            raise ValueError("result magnitude is too large")
        return value

    def calculate(node):
        if isinstance(node, ast.Expression):
            return calculate(node.body)
        if isinstance(node, ast.Constant):
            return bounded(node.value)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = calculate(node.operand)
            return bounded(-value if isinstance(node.op, ast.USub) else value)
        if isinstance(node, ast.BinOp):
            left, right = calculate(node.left), calculate(node.right)
            if isinstance(node.op, ast.Pow):
                if abs(right) > 100:
                    raise ValueError("exponent magnitude is limited to 100")
                if isinstance(left, int) and isinstance(right, int) and right > 0 and left.bit_length() * right > max_bits:
                    raise ValueError("result magnitude is too large")
                return bounded(left ** right)
            operation = binary_ops.get(type(node.op))
            if operation is None:
                raise ValueError("unsupported expression")
            if isinstance(node.op, ast.Mult) and isinstance(left, int) and isinstance(right, int):
                if left and right and left.bit_length() + right.bit_length() > max_bits + 1:
                    raise ValueError("result magnitude is too large")
            return bounded(operation(left, right))
        raise ValueError("unsupported expression")

    try:
        result = calculate(tree)
    except (SyntaxError, RecursionError, MemoryError, ZeroDivisionError, OverflowError) as exc:
        raise ValueError("invalid or out-of-range calculation") from exc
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


def _csv_inspect(args: dict) -> dict:
    import csv
    import io
    raw = args.get("csv", "")
    if not isinstance(raw, str) or not raw.strip() or len(raw) > MAX_INPUT:
        raise ValueError("csv must contain 1-8000 characters")
    try:
        reader = csv.DictReader(io.StringIO(raw))
        headers = reader.fieldnames or []
        if not headers or len(headers) > 100:
            raise ValueError("CSV must have 1-100 header columns")
        rows = []
        row_count = 0
        for row in reader:
            row_count += 1
            if row_count <= 10:
                rows.append(row)
            if row_count > 500:
                raise ValueError("CSV is limited to 500 data rows")
        return {"columns": headers, "column_count": len(headers), "row_count": row_count,
                "preview": rows, "preview_rows": len(rows)}
    except csv.Error as exc:
        raise ValueError("invalid_csv") from exc


def _web_search(args: dict) -> dict:
    """Search the DuckDuckGo HTML endpoint; fixed destination, bounded response and timeout."""
    from html.parser import HTMLParser
    from urllib.parse import urlencode, urlparse, parse_qs, unquote
    from urllib.request import Request, urlopen

    query = args.get("query", "")
    limit = args.get("limit", 5)
    if not isinstance(query, str) or not query.strip() or len(query) > 200:
        raise ValueError("query must contain 1-200 characters")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 10:
        raise ValueError("limit must be an integer from 1 to 10")

    class ResultParser(HTMLParser):
        def __init__(self):
            super().__init__()
            self.results = []
            self.current = None
            self.capture = None
            self.buffer = []

        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            classes = attrs.get("class", "").split()
            if tag == "a" and "result__a" in classes and len(self.results) < limit:
                self.current = {"title": "", "url": attrs.get("href", "")}
                self.capture = "title"
                self.buffer = []
            elif tag in ("a", "div", "td") and any(x in classes for x in ("result__snippet", "result-snippet")):
                if self.results and self.capture is None:
                    self.current = self.results[-1]
                    self.capture = "snippet"
                    self.buffer = []
            elif tag == "a" and self.current is None and "result__a" in classes:
                self.current = {"title": "", "url": attrs.get("href", "")}
                self.capture = "title"
                self.buffer = []

        def handle_data(self, data):
            if self.capture:
                self.buffer.append(data)

        def handle_endtag(self, tag):
            if self.capture and ((self.capture == "title" and tag == "a") or
                                 (self.capture == "snippet" and tag in ("a", "div", "td"))):
                text_value = re.sub(r"\s+", " ", " ".join(self.buffer)).strip()
                if self.current is not None:
                    if self.capture == "title":
                        self.current["title"] = text_value[:300]
                        if self.current["title"] and self.current["url"]:
                            self.results.append(self.current)
                    else:
                        self.current["snippet"] = text_value[:700]
                self.current = None
                self.capture = None
                self.buffer = []

    params = urlencode({"q": query.strip(), "kl": "us-en"})
    request = Request("https://html.duckduckgo.com/html/?" + params,
                      headers={"User-Agent": "Mozilla/5.0 (compatible; JARVISSearch/1.0)",
                               "Accept": "text/html"})
    try:
        with urlopen(request, timeout=8) as response:
            html = response.read(1_000_000).decode("utf-8", "replace")
        parser = ResultParser()
        parser.feed(html)
    except Exception as exc:
        raise RuntimeError("web_search_unavailable") from exc

    results = []
    for item in parser.results[:limit]:
        url = item["url"]
        if url.startswith("//"):
            url = "https:" + url
        parsed = urlparse(url)
        if parsed.hostname and parsed.hostname.endswith("duckduckgo.com") and parsed.path.startswith("/l/"):
            target = parse_qs(parsed.query).get("uddg", [""])[0]
            if target:
                url = unquote(target)
        final = urlparse(url)
        if final.scheme not in ("http", "https") or not final.hostname:
            continue
        results.append({"title": item["title"], "url": url,
                        "snippet": item.get("snippet", "")})
    return {"query": query.strip(), "provider": "DuckDuckGo", "results": results,
            "count": len(results), "note": "Public search adapter; results depend on provider availability and may change."}


def _wiki_search(args: dict) -> dict:
    """Search Wikipedia's public API; no API key and no user-controlled destination URL."""
    from urllib.parse import urlencode
    from urllib.request import Request, urlopen
    query = args.get("query", "")
    limit = args.get("limit", 5)
    if not isinstance(query, str) or not query.strip() or len(query) > 200:
        raise ValueError("query must contain 1-200 characters")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 10:
        raise ValueError("limit must be an integer from 1 to 10")
    params = urlencode({"action": "query", "list": "search", "srsearch": query.strip(),
                        "format": "json", "utf8": 1, "srlimit": limit})
    request = Request(
        "https://en.wikipedia.org/w/api.php?" + params,
        headers={"User-Agent": "JARVIS-Assistant/1.0 (public encyclopedia search)", "Accept": "application/json"},
    )
    try:
        with urlopen(request, timeout=8) as response:
            payload = json.loads(response.read(1_000_000).decode("utf-8", "replace"))
    except Exception as exc:
        # Keep provider details and network data out of the response.
        raise RuntimeError("wikipedia_search_unavailable") from exc
    rows = payload.get("query", {}).get("search", [])
    results = []
    for row in rows[:limit]:
        title = str(row.get("title", ""))[:300]
        results.append({
            "title": title,
            "snippet": re.sub(r"<[^>]*>", "", str(row.get("snippet", "")))[:700],
            "url": "https://en.wikipedia.org/wiki/" + title.replace(" ", "_"),
        })
    return {"query": query.strip(), "provider": "Wikipedia", "results": results,
            "count": len(results), "note": "Encyclopedia results only; this is not a full-web search."}


def _document_extract(args: dict) -> dict:
    """Extract text from a bounded text/JSON/CSV, DOCX or best-effort text-based PDF upload."""
    import base64
    import io
    import zipfile
    import xml.etree.ElementTree as ET
    import zlib

    name = args.get("filename", "document.txt")
    encoded = args.get("content_base64", "")
    if not isinstance(name, str) or len(name) > 200:
        raise ValueError("filename must be at most 200 characters")
    if not isinstance(encoded, str) or not encoded or len(encoded) > 1_500_000:
        raise ValueError("content_base64 must contain a file of at most about 1 MB")
    try:
        raw = base64.b64decode(encoded, validate=True)
    except Exception as exc:
        raise ValueError("invalid_base64") from exc
    if not raw or len(raw) > 1_000_000:
        raise ValueError("file must be between 1 byte and 1 MB")
    ext = name.lower().rsplit(".", 1)[-1] if "." in name else "txt"
    text_value = ""
    if ext in ("txt", "md", "csv", "json", "log", "xml", "html"):
        text_value = raw.decode("utf-8-sig", "replace")
        if ext == "json":
            try:
                text_value = json.dumps(json.loads(text_value), ensure_ascii=False, indent=2)
            except json.JSONDecodeError as exc:
                raise ValueError("invalid_json_document") from exc
        elif ext == "html":
            from html import unescape
            text_value = re.sub(r"(?is)<(script|style)\b.*?</\1>", " ", text_value)
            text_value = re.sub(r"(?s)<[^>]+>", " ", text_value)
            text_value = re.sub(r"\s+", " ", unescape(text_value))
    elif ext == "docx":
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as zf:
                info = zf.getinfo("word/document.xml")
                if info.file_size > 5_000_000:
                    raise ValueError("docx document XML exceeds extraction limit")
                xml = zf.read("word/document.xml")
            root = ET.fromstring(xml)
            text_value = "\n".join("".join(p.itertext()) for p in root.iter()
                                    if p.tag.endswith("}p"))
        except Exception as exc:
            raise ValueError("invalid_docx_document") from exc
    elif ext == "pdf":
        # Best-effort extraction for text-based PDFs; scanned/image-only PDFs need OCR.
        try:
            pdf = raw.decode("latin-1", "ignore")
            chunks = []
            for stream_match in re.finditer(r"stream\r?\n(.*?)\r?\nendstream", pdf, re.S):
                stream = stream_match.group(1).encode("latin-1", "ignore")
                prefix = pdf[max(0, stream_match.start()-300):stream_match.start()]
                if "FlateDecode" in prefix:
                    try:
                        decompressor = zlib.decompressobj()
                        stream = decompressor.decompress(stream, 2_000_000)
                        if decompressor.unconsumed_tail:
                            continue
                    except zlib.error:
                        continue
                s = stream.decode("latin-1", "ignore")
                # Extract common PDF text-showing operators; handle literal strings and hex strings.
                for m in re.finditer(r"\(((?:\\.|[^\\)])*)\)\s*Tj|\[((?:.|\n)*?)\]\s*TJ|<([0-9A-Fa-f\s]+)>\s*Tj", s):
                    if m.group(1) is not None:
                        value = re.sub(r"\\([\\()])", r"\1", m.group(1))
                        value = re.sub(r"\\[nrtbf]", " ", value)
                        chunks.append(value)
                    elif m.group(2) is not None:
                        parts = re.findall(r"\(((?:\\.|[^\\)])*)\)", m.group(2))
                        chunks.extend(re.sub(r"\\([\\()])", r"\1", p) for p in parts)
                    elif m.group(3) is not None:
                        try:
                            value = bytes.fromhex(re.sub(r"\s+", "", m.group(3)))
                            chunks.append(value.decode("utf-16-be" if value.startswith(b"\xfe\xff") else "latin-1", "ignore"))
                        except ValueError:
                            pass
            text_value = "\n".join(x for x in chunks if x.strip())
        except Exception as exc:
            raise ValueError("pdf_text_extraction_failed") from exc
        if not text_value.strip():
            return {"filename": name, "format": ext, "characters": 0, "text": "",
                    "note": "No extractable text found. This may be a scanned PDF; OCR is not included."}
    else:
        raise ValueError("supported formats: txt, md, csv, json, log, xml, html, docx, pdf")
    text_value = text_value[:MAX_INPUT * 4]
    return {"filename": name, "format": ext, "characters": len(text_value),
            "text": text_value, "truncated": len(text_value) >= MAX_INPUT * 4,
            "note": "PDF extraction is best-effort; scanned PDFs require OCR." if ext == "pdf" else ""}


def _reverse_engineering(args: dict) -> dict:
    """Delegate to the bounded static-only file analyzer."""
    from jarvis_reverse_engineering import analyze_file
    return analyze_file(args)


def _reverse_engagement(args: dict) -> dict:
    """Create user-reviewed engagement suggestions; never post or contact anyone."""
    post = args.get("post_text", "")
    goal = args.get("goal", "start_conversation")
    tone = args.get("tone", "curious")
    platform = args.get("platform", "unspecified")
    context = args.get("audience_context", "")
    if not isinstance(post, str) or not post.strip() or len(post) > 3000:
        raise ValueError("post_text must contain 1-3000 characters")
    allowed_goals = {"start_conversation", "add_insight", "ask_question", "build_relationship"}
    if not isinstance(goal, str) or goal not in allowed_goals:
        raise ValueError("goal must be one of: " + ", ".join(sorted(allowed_goals)))
    allowed_tones = {"friendly", "professional", "curious", "concise"}
    if not isinstance(tone, str) or tone not in allowed_tones:
        raise ValueError("tone must be one of: " + ", ".join(sorted(allowed_tones)))
    if not isinstance(platform, str) or len(platform) > 60:
        raise ValueError("platform must be a string of at most 60 characters")
    if not isinstance(context, str) or len(context) > 500:
        raise ValueError("audience_context must be a string of at most 500 characters")
    clean = re.sub(r"\s+", " ", post).strip()
    excerpt = clean[:180] + ("…" if len(clean) > 180 else "")
    tone_openers = {
        "friendly": "I like the way you framed this.",
        "professional": "Thanks for sharing this perspective.",
        "curious": "Interesting point.",
        "concise": "Good point.",
    }
    goal_prompts = {
        "start_conversation": "What has been the most useful lesson from this in practice?",
        "add_insight": "One angle worth considering is how this works in day-to-day practice.",
        "ask_question": "What would you recommend as the first practical step for someone starting here?",
        "build_relationship": "I appreciate you sharing this; I'd be interested to hear more about your experience.",
    }
    if goal == "add_insight":
        draft = f"{tone_openers[tone]} {goal_prompts[goal]} I’d be interested in how you’d apply it to: “{excerpt}”"
    else:
        draft = f"{tone_openers[tone]} {goal_prompts[goal]} (in response to: “{excerpt}”)"
    plan = [
        "Read the full public post and check the author's intended meaning before replying.",
        "Choose one specific claim or detail to respond to; avoid generic praise and copied comments.",
        "Personalize the draft with your genuine experience or a concrete, relevant follow-up.",
        "Review for accuracy and tone, then manually decide whether to publish.",
    ]
    if context.strip():
        plan.insert(1, "Use the supplied audience context when personalizing: " + context.strip()[:300])
    return {
        "mode": "suggestion_only",
        "platform": platform.strip() or "unspecified",
        "goal": goal,
        "tone": tone,
        "post_excerpt": excerpt,
        "draft_replies": [draft],
        "engagement_plan": plan,
        "sent": False,
        "requires_user_review": True,
        "limitations": [
            "This tool does not access accounts, scrape private data, or publish, like, follow, or message.",
            "Suggestions are a starting point; verify context and personalize before use.",
        ],
    }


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
    "csv_inspect": {"description": "Inspect CSV headers, row count, and a preview of up to 10 rows", "input": {"csv": "string"}, "run": _csv_inspect},
    "document_extract": {"description": "Extract text from bounded TXT, Markdown, CSV, JSON, DOCX, HTML, XML or best-effort text PDF uploads", "input": {"filename": "string", "content_base64": "base64 string"}, "run": _document_extract},
    "web_search": {"description": "Search the public web through DuckDuckGo HTML results", "input": {"query": "string", "limit": "integer 1-10"}, "run": _web_search},
    "onion_fetch": {"description": "Read-only fetch of a public .onion page through an explicitly configured Tor HTTP proxy; HTML/text only, no redirects or downloads", "input": {"url": "absolute HTTP(S) .onion URL"}, "run": lambda args: __import__("jarvis_onion_gateway").onion_fetch(args)},
    "wiki_search": {"description": "Search Wikipedia articles over the public MediaWiki API", "input": {"query": "string", "limit": "integer 1-10"}, "run": _wiki_search},
    "url_validate": {"description": "Validate and parse an HTTP(S) URL without making a network request", "input": {"url": "string"}, "run": _url_validate},
    "reverse_engineering": {"description": "Safely inspect a supplied file (max 5 MiB): identify format, calculate hashes, extract printable strings, and preview ZIP/APK metadata without executing it", "input": {"filename": "string", "content_base64": "base64 string"}, "run": _reverse_engineering},
    "rea_status": {"description": "Check whether the optional local REA reverse-engineering CLI is installed on this JARVIS host", "input": {}, "run": lambda args: __import__("jarvis_rea_integration").status(args)},
    "rea_analyze": {"description": "Run an allowlisted REA static-analysis workflow on a local absolute path: android_apk, managed_artifact, managed_members, generic_artifact, javascript_application, elf_notes, sqlite_database. Requires REA installed on the JARVIS host.", "input": {"workflow": "allowlisted workflow name", "target": "absolute local file/directory path"}, "run": lambda args: __import__("jarvis_rea_integration").analyze(args)},
    "reverse_engagement": {"description": "Create user-reviewed, suggestion-only replies and an engagement plan for user-supplied public-post text; never publishes or contacts anyone", "input": {"post_text": "string", "goal": "optional goal", "tone": "optional tone", "platform": "optional string", "audience_context": "optional string"}, "run": _reverse_engagement},
    "satellite_imagery_search": {"description": "Search public Sentinel-2 or Landsat satellite scene metadata for an area and date range; returns existing scene asset links, not live imagery", "input": {"bbox": "[west,south,east,north]", "start_date": "YYYY-MM-DD", "end_date": "YYYY-MM-DD", "collection": "sentinel-2-l2a|landsat-c2-l2", "max_cloud_cover": "0-100", "limit": "1-10"}, "run": lambda args: __import__("jarvis_satellite_imagery").search(args)},
    "satellite_tasking_quote": {"description": "Get a Planet high-resolution satellite tasking price estimate; requires PL_API_KEY and does not submit an order", "input": {"geometry": "GeoJSON Point or Polygon"}, "run": lambda args: __import__("jarvis_planet_tasking").quote(args)},
    "satellite_tasking_submit": {"description": "Submit a paid Planet satellite capture order ONLY after the user has reviewed a quote and explicitly approved the cost; set confirm_cost=true only after that approval", "input": {"geometry": "GeoJSON Point or Polygon", "name": "optional order name", "product": "optional one_time_tasking", "confirm_cost": "true only after explicit user cost approval"}, "run": lambda args: __import__("jarvis_planet_tasking").submit(args)},
    "satellite_tasking_status": {"description": "Retrieve a Planet satellite tasking order and its capture/delivery status", "input": {"order_id": "UUID returned by satellite_tasking_submit"}, "run": lambda args: __import__("jarvis_planet_tasking").status(args)},
    "free_network_status": {"description": "Detect OS-visible network interfaces and test internet reachability using bounded public TCP probes; no credentials or settings changed", "input": {}, "run": lambda args: __import__("jarvis_network_manager").status(args)},
    "free_network_diagnostics": {"description": "Diagnose online/offline connectivity and recommend free offline fallback; does not activate satellite service", "input": {}, "run": lambda args: __import__("jarvis_network_manager").diagnostics(args)},
    "sms_owned_numbers": {"description": "List phone numbers owned by the configured Twilio account; read-only and requires server-side credentials", "input": {}, "run": lambda args: __import__("jarvis_sms_gateway").owned_numbers(args)},
    "sms_inbox": {"description": "Read inbound SMS for an E.164 number only after verifying it is owned by the configured Twilio account; read-only", "input": {"phone_number": "owned E.164 phone number", "limit": "integer 1-50"}, "run": lambda args: __import__("jarvis_sms_gateway").inbox(args)},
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
