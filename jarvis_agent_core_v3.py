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

HOST = os.getenv("JARVIS_HOST", "0.0.0.0")
PORT = int(os.getenv("JARVIS_PORT", "8081"))
OLLAMA = os.getenv("JARVIS_OLLAMA", "http://127.0.0.1:11434").rstrip("/")
MODEL = os.getenv("JARVIS_MODEL", "qwen2.5:3b")
SAFE_MODE = os.getenv("JARVIS_SAFE_MODE", "true").lower() not in {"0", "false", "no"}
MEMORY_FILE = os.getenv("JARVIS_MEMORY", os.path.join(os.path.dirname(__file__), "memory.json"))

_jobs: dict[str, dict] = {}
_lock = threading.Lock()
DANGEROUS = re.compile(r"\b(delete|remove|format|shutdown|restart|wipe|erase|send money|transfer money|buy|purchase|pay|publish|post|email|message|upload|install|uninstall)\b", re.I)

def load_memory():
    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            x = json.load(f)
            return x if isinstance(x, dict) else {"facts": [], "history": []}
    except (OSError, json.JSONDecodeError):
        return {"facts": [], "history": []}

def save_memory(m):
    tmp = MEMORY_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(m, f, ensure_ascii=False, indent=2)
    os.replace(tmp, MEMORY_FILE)

def new_job(status="completed", **extra):
    jid = "job_" + uuid.uuid4().hex[:10]
    item = {"job_id": jid, "status": status, "created_at": dt.datetime.now().astimezone().isoformat(), **extra}
    with _lock:
        _jobs[jid] = item
    return item

def safe_calc(expr: str):
    # Bound input size and exponent magnitude to reduce denial-of-service risk.
    if not isinstance(expr, str) or not expr.strip() or len(expr) > 200:
        raise ValueError("expression must be 1-200 characters")
    tree = ast.parse(expr, mode="eval")
    allowed = (ast.Expression, ast.Constant, ast.UnaryOp, ast.UAdd, ast.USub,
               ast.BinOp, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv,
               ast.Mod, ast.Pow, ast.Load, ast.LShift, ast.RShift, ast.BitAnd,
               ast.BitOr, ast.BitXor)
    for n in ast.walk(tree):
        if not isinstance(n, allowed):
            raise ValueError("unsupported expression")
        if isinstance(n, ast.Constant) and (not isinstance(n.value, (int, float)) or isinstance(n.value, bool)):
            raise ValueError("numbers only")
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.Pow):
            if not isinstance(n.right, ast.Constant) or not isinstance(n.right.value, (int, float)) or abs(n.right.value) > 100:
                raise ValueError("exponent magnitude is limited to 100")
        if isinstance(n, ast.BinOp) and isinstance(n.op, (ast.LShift, ast.RShift)):
            if not isinstance(n.right, ast.Constant) or not isinstance(n.right.value, int) or abs(n.right.value) > 1000:
                raise ValueError("shift magnitude is limited to 1000")
    result = eval(compile(tree, "<calc>", "eval"), {"__builtins__": {}}, {})
    if isinstance(result, (int, float)) and (abs(result) > 10**100 or (isinstance(result, float) and result != result)):
        raise ValueError("result magnitude is too large")
    return result

def ollama_chat(message: str, memory: dict):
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

def handle_message(message: str):
    message = str(message or "").strip()
    if not message:
        return {"status": "error", "error": "message_required"}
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
    elif SAFE_MODE and DANGEROUS.search(message):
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
    memory.setdefault("history", []).append({"ts": dt.datetime.now().astimezone().isoformat(), "user": message, "assistant": answer})
    memory["history"] = memory["history"][-50:]
    save_memory(memory)
    return {"status": "completed", "job_id": job["job_id"], "answer": answer, "model": MODEL}

class Handler(BaseHTTPRequestHandler):
    server_version = "JARVIS-Agent-Core/3.0"
    def _send(self, code, obj):
        raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET,POST,OPTIONS")
        self.end_headers()
        if code != 204:
            self.wfile.write(raw)
    def do_OPTIONS(self): self._send(204, {})
    def do_GET(self):
        if self.path == "/api/health":
            self._send(200, {"core":"online","agent_pipeline":"ready","memory":"ready","model":MODEL,"safe_mode":SAFE_MODE,"ollama":OLLAMA})
        elif self.path.startswith("/api/job/"):
            jid=self.path.rsplit("/",1)[-1]
            with _lock: job=_jobs.get(jid)
            self._send(200 if job else 404, job or {"error":"job_not_found"})
        else: self._send(404, {"error":"not_found"})
    def do_POST(self):
        if self.path == "/api/chat":
            try:
                n=int(self.headers.get("Content-Length","0"))
                body=json.loads(self.rfile.read(n).decode("utf-8"))
                self._send(200, handle_message(body.get("message") or body.get("text") or body.get("prompt")))
            except Exception as e: self._send(400, {"status":"error","error":type(e).__name__,"message":str(e)})
        elif self.path == "/api/approve":
            try:
                n=int(self.headers.get("Content-Length","0"))
                body=json.loads(self.rfile.read(n).decode("utf-8"))
                jid=body.get("job_id")
                with _lock: job=_jobs.get(jid)
                if not job or job.get("status")!="approval_required":
                    self._send(404,{"error":"approval_job_not_found"}); return
                job["status"]="approved_not_executed"
                job["approved_at"]=dt.datetime.now().astimezone().isoformat()
                self._send(200,job)
            except Exception as e: self._send(400,{"error":type(e).__name__,"message":str(e)})
        else: self._send(404,{"error":"not_found"})
    def log_message(self, fmt, *args): print("[JARVIS]", fmt % args)

def main():
    print(f"JARVIS Agent Core V3 listening on http://{HOST}:{PORT}")
    print(f"Model: {MODEL} | Ollama: {OLLAMA} | Safe Mode: {SAFE_MODE}")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()

if __name__ == "__main__": main()
