#!/usr/bin/env python3
"""JARVIS Agent Core V3 - stdlib-only local backend.

Endpoints:
  GET  /api/health
  POST /api/chat   {message: str}
  POST /api/approve {job_id: str}

Environment:
  JARVIS_HOST=0.0.0.0
  JARVIS_PORT=8081
  JARVIS_OLLAMA=http://127.0.0.1:11434
  JARVIS_MODEL=qwen2.5:3b
  JARVIS_SAFE_MODE=true

Designed to be additive: it does not require FastAPI/Flask and keeps risky actions
behind an approval gate. Normal chat is forwarded to Ollama when available.
"""
from __future__ import annotations
import ast, datetime as dt, json, os, re, threading, time, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import URLError
from urllib.request import Request, urlopen

import jarvis_security_audit_mode as security_audit_mode

HOST = os.getenv("JARVIS_HOST", "127.0.0.1")
PORT = int(os.getenv("JARVIS_PORT", "8081"))
OLLAMA = os.getenv("JARVIS_OLLAMA", "http://127.0.0.1:11434").rstrip("/")
MODEL = os.getenv("JARVIS_MODEL", "qwen2.5:3b")
SAFE_MODE = os.getenv("JARVIS_SAFE_MODE", "true").lower() not in {"0", "false", "no"}
MEMORY_FILE = os.getenv("JARVIS_MEMORY", os.path.join(os.path.dirname(__file__), "memory.json"))
MAX_REQUEST_BODY_BYTES = 64_000
LOCAL_ALLOWED_ORIGINS = {x.strip() for x in os.getenv("JARVIS_LOCAL_ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173").split(",") if x.strip()}

from collections import OrderedDict
_jobs: "OrderedDict[str, dict]" = OrderedDict()
_lock = threading.Lock()
_memory_lock = threading.Lock()
MAX_JOBS = 500
MAX_MESSAGE_CHARS = 8000
DANGEROUS = re.compile(r"\b(delete|remove|format|shutdown|restart|wipe|erase|send money|transfer money|buy|purchase|pay|publish|post|email|upload|install|uninstall)\b", re.I)

_INFORMATIONAL = re.compile(r"^\s*(what|why|how|who|when|where|which|explain|define|meaning|difference|kya|kaise|kyu|kyun|kaun|kab|kahan|tell me about|describe)\b", re.I)
_BENIGN = re.compile(r"\b(pay attention|post office|message queue|format of|resume format)\b", re.I)
_HINDI_ACTIONS = re.compile(r"\b(mita|hata|bhej|kharid|band kar)\b", re.I)


def is_high_impact(message: str) -> bool:
    """Text heuristic: imperative action verbs need approval; plain questions do not.
    Real tools must still enforce their own approval."""
    scrubbed = _BENIGN.sub(" ", str(message))
    if not (DANGEROUS.search(scrubbed) or _HINDI_ACTIONS.search(scrubbed)):
        return False
    return not _INFORMATIONAL.match(scrubbed)


def load_memory():
    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            x = json.load(f)
            return x if isinstance(x, dict) else {"facts": [], "history": []}
    except (OSError, json.JSONDecodeError):
        return {"facts": [], "history": []}

def save_memory(m):
    tmp = f"{MEMORY_FILE}.{os.getpid()}.{threading.get_ident()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)
    os.replace(tmp, MEMORY_FILE)

def new_job(status="completed", **extra):
    jid = "job_" + uuid.uuid4().hex[:10]
    item = {"job_id": jid, "status": status, "created_at": dt.datetime.now().astimezone().isoformat(), **extra}
    with _lock:
        _jobs[jid] = item
        while len(_jobs) > MAX_JOBS:  # bounded: evict oldest
            _jobs.popitem(last=False)
    return item

_MAX_BITS = 4096
_BINOPS = {ast.Add: lambda x, y: x + y, ast.Sub: lambda x, y: x - y, ast.Mult: lambda x, y: x * y,
           ast.Div: lambda x, y: x / y, ast.FloorDiv: lambda x, y: x // y, ast.Mod: lambda x, y: x % y,
           ast.BitAnd: lambda x, y: x & y, ast.BitOr: lambda x, y: x | y, ast.BitXor: lambda x, y: x ^ y}


def _bounded(v):
    if isinstance(v, int) and v.bit_length() > _MAX_BITS:
        raise ValueError("result magnitude is too large")
    if isinstance(v, float) and (v != v or abs(v) > 1e300):
        raise ValueError("result magnitude is too large")
    return v


def _calc(node):
    """Evaluate arithmetic, bounding EVERY intermediate value (a static check on the exponent
    alone is not enough: ((9**100)**100)**100 ... nests into an unbounded computation)."""
    if isinstance(node, ast.Expression):
        return _calc(node.body)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise ValueError("numbers only")
        return _bounded(node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        v = _calc(node.operand)
        return -v if isinstance(node.op, ast.USub) else v
    if isinstance(node, ast.BinOp):
        l, r = _calc(node.left), _calc(node.right)
        op = type(node.op)
        if op is ast.Pow:
            if abs(r) > 100:
                raise ValueError("exponent magnitude is limited to 100")
            if isinstance(l, int) and isinstance(r, int) and r > 0 and l.bit_length() * r > _MAX_BITS:
                raise ValueError("result magnitude is too large")
            return _bounded(l ** r)
        if op in (ast.LShift, ast.RShift):
            if not isinstance(l, int) or not isinstance(r, int) or r < 0 or r > 1000:
                raise ValueError("shift magnitude is limited to 1000")
            return _bounded(l << r if op is ast.LShift else l >> r)
        if op in _BINOPS:
            return _bounded(_BINOPS[op](l, r))
    raise ValueError("unsupported expression")


def safe_calc(expr: str):
    if not isinstance(expr, str) or not expr.strip() or len(expr) > 200:
        raise ValueError("expression must be 1-200 characters")
    try:
        tree = ast.parse(expr, mode="eval")
        return _calc(tree)
    except (SyntaxError, RecursionError, MemoryError):
        raise ValueError("invalid expression")
    except (ZeroDivisionError, OverflowError) as e:
        raise ValueError(type(e).__name__)


def local_ollama_chat(message: str, memory: dict):
    if security_audit_mode.is_security_audit_request(message):
        message = security_audit_mode.prepare_security_audit_message(message) or "Start the security audit intake for the JARVIS project."
        # Do not mix personal memory into a security-audit system prompt.
        prompt = security_audit_mode.AUDIT_SYSTEM_PROMPT + "\n\nUser request: " + message
    else:
        prompt = (
            "You are JARVIS, a helpful personal AI assistant. Answer naturally in the user's language "
            "(Hindi/Hinglish/English as appropriate). Do not invent current date/time or claim tools were used "
            "unless the server actually used them. Be concise unless detail is requested.\n\n"
            f"Recent memory: {json.dumps(memory.get('facts', [])[-12:], ensure_ascii=False)}\n"
            f"User: {message}\nJARVIS:"
        )
    payload = json.dumps({"model": MODEL, "prompt": prompt, "stream": False}).encode()
    req = Request(OLLAMA + "/api/generate", data=payload, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urlopen(req, timeout=45) as r:
            data = json.loads(r.read().decode("utf-8", "replace"))
        answer = str(data.get("response", "")).strip()
        if answer:
            return answer, None
        return None, "EMPTY_MODEL_RESPONSE"
    except (URLError, TimeoutError, OSError, json.JSONDecodeError) as e:
        return None, f"OLLAMA_UNAVAILABLE: {type(e).__name__}"


# Keep a stable reference to local inference even when the cloud gateway wraps ollama_chat.
ollama_chat = local_ollama_chat

def handle_message(message: str, remember: bool = True):
    """remember=False: never write this exchange to the shared memory file (used for anonymous public chat)."""
    message = str(message or "").strip()
    if not message:
        return {"status": "error", "error": "message_required"}
    if len(message) > MAX_MESSAGE_CHARS:
        return {"status": "error", "error": "message_too_long"}
    memory = load_memory()
    low = message.lower()
    if re.fullmatch(r"(?:what(?:'s| is) )?(?:the )?(?:date|today(?:'s date)?)\??", low):
        now = dt.datetime.now().astimezone()
        answer = now.strftime("Today is %A, %d %B %Y.")
        job = new_job(result_type="system_time")
    elif re.fullmatch(r"(?:what(?:'s| is) )?(?:the )?(?:time|current time)\??", low):
        now = dt.datetime.now().astimezone()
        answer = now.strftime("The current local time is %I:%M %p.")
        job = new_job(result_type="system_time")
    elif low.startswith("calculate ") or low.startswith("calc "):
        expr = message.split(" ", 1)[1].strip()
        try:
            result = safe_calc(expr)
            answer = f"{expr} = {result}"
            job = new_job(result_type="calculator", expression=expr, result=result)
        except Exception as e:
            return {"status": "error", "error": "invalid_calculation", "message": str(e)}
    elif SAFE_MODE and is_high_impact(message):
        job = new_job(status="approval_required", action=message, reason="high-impact or destructive action")
        return {"status": "approval_required", "job_id": job["job_id"],
                "message": "Safe Mode is active. Approval is required before this action can execute.",
                "reason": job["reason"]}
    else:
        answer, err = ollama_chat(message, memory)
        if answer is None:
            answer = "JARVIS received your task, but the configured AI provider is not reachable or is not configured right now."
            job = new_job(status="degraded", model_error=err)
            return {"status": "degraded", "job_id": job["job_id"], "answer": answer, "error": err}
        job = new_job(result_type="llm", model=MODEL)
    if remember:
        with _memory_lock:  # serialise read-modify-write
            memory = load_memory()
            memory.setdefault("history", []).append({"ts": dt.datetime.now().astimezone().isoformat(), "user": message, "assistant": answer})
            memory["history"] = memory["history"][-50:]
            save_memory(memory)
    return {"status": "completed", "job_id": job["job_id"], "answer": answer, "model": MODEL}

class Handler(BaseHTTPRequestHandler):
    server_version = "JARVIS-Agent-Core/3.0"
    def _send(self, code, obj):
        raw = b"" if code == 204 else json.dumps(obj, ensure_ascii=False).encode("utf-8")
        origin = self.headers.get("Origin", "")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        if origin and origin in LOCAL_ALLOWED_ORIGINS:
            self.send_header("Access-Control-Allow-Origin", origin)
            self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET,POST,OPTIONS")
        self.end_headers()
        if code != 204:
            self.wfile.write(raw)

    def _read_json_object(self):
        try:
            raw_length = self.headers.get("Content-Length", "")
            if not raw_length.isdigit():
                self._send(400, {"error": "invalid_content_length"})
                return None
            length = int(raw_length)
            if length < 1 or length > MAX_REQUEST_BODY_BYTES:
                self._send(413, {"error": "invalid_body_size", "max_bytes": MAX_REQUEST_BODY_BYTES})
                return None
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(body, dict):
                self._send(400, {"error": "json_object_required"})
                return None
            return body
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
            self._send(400, {"error": "invalid_json"})
            return None

    def do_OPTIONS(self):
        origin = self.headers.get("Origin", "")
        if origin and origin not in LOCAL_ALLOWED_ORIGINS:
            self._send(403, {"error": "origin_not_allowed"})
            return
        self._send(204, {})

    def do_GET(self):
        if self.path == "/api/health":
            self._send(200, {"core":"online","agent_pipeline":"ready","memory":"ready","model":MODEL,"safe_mode":SAFE_MODE,"ollama":OLLAMA})
        elif self.path.startswith("/api/job/"):
            jid=self.path.rsplit("/",1)[-1]
            with _lock: job=_jobs.get(jid)
            self._send(200 if job else 404, job or {"error":"job_not_found"})
        else: self._send(404, {"error":"not_found"})
    def do_POST(self):
        if self.path not in ("/api/chat", "/api/approve"):
            self._send(404, {"error": "not_found"})
            return
        body = self._read_json_object()
        if body is None:
            return
        if self.path == "/api/chat":
            result = handle_message(body.get("message") or body.get("text") or body.get("prompt"))
            self._send(200, result)
        else:
            jid = body.get("job_id")
            with _lock:
                job = _jobs.get(jid) if isinstance(jid, str) else None
                if not job or job.get("status") != "approval_required":
                    self._send(404, {"error": "approval_job_not_found"})
                    return
                job["status"] = "approved_not_executed"
                job["approved_at"] = dt.datetime.now().astimezone().isoformat()
                result = dict(job)
            self._send(200, result)

def main():
    print(f"JARVIS Agent Core V3 listening on http://{HOST}:{PORT}")
    print(f"Model: {MODEL} | Ollama: {OLLAMA} | Safe Mode: {SAFE_MODE}")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()

if __name__ == "__main__": main()
