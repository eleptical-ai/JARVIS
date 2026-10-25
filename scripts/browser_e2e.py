"""Real-browser end-to-end check of the JARVIS web client (headless Chromium via Playwright).

Starts the actual gateway on loopback and a FAKE OpenAI-compatible provider on loopback, so the whole
browser -> gateway -> provider path runs without any real AI key or network. The provider is a stand-in:
this proves the client/gateway wiring, not the quality or availability of a real model.

    pip install playwright && python -m playwright install chromium && python scripts/browser_e2e.py
Set CHROMIUM_PATH to use an existing Chromium binary. Exits 1 on any failed check.
"""
import json
import os
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
TOKEN = "e2e-gateway-token-0123456789"
fd, MEM = tempfile.mkstemp(suffix=".json")
os.close(fd)
os.unlink(MEM)


class FakeProvider(BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", "0")))
        raw = json.dumps({"choices": [{"message": {"content": "FAKE-PROVIDER reply: namaste!"}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, *a):
        pass


provider = ThreadingHTTPServer(("127.0.0.1", 0), FakeProvider)
os.environ.update(JARVIS_API_TOKEN=TOKEN, AI_API_KEY="e2e-fake-provider-key", AI_PROVIDER="openai_compatible",
                  AI_BASE_URL="http://127.0.0.1:%d" % provider.server_address[1], AI_MODEL="fake-model",
                  JARVIS_MEMORY=MEM, JARVIS_PUBLIC_CHAT_LIMIT="100", JARVIS_PUBLIC_CHAT="true")
import jarvis_cloud as cloud  # noqa: E402

gateway = ThreadingHTTPServer(("127.0.0.1", 0), cloud.Handler)
for srv in (provider, gateway):
    threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d" % gateway.server_address[1]

from playwright.sync_api import sync_playwright  # noqa: E402

failed = []


def check(ok, name):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        failed.append(name)


with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or None)
    page = browser.new_page(viewport={"width": 390, "height": 800})
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(BASE + "/")
    page.wait_for_function("document.querySelector('#health').textContent.includes('AI configured')")
    check(True, "health badge reports AI configured")

    page.fill("#message", "calculate 125*48")
    page.click("#send")
    page.wait_for_function("document.querySelector('#chatlog').innerText.includes('125*48 = 6000')")
    check(True, "public chat: calculator answer shown")

    page.fill("#message", "namaste jarvis, kaise ho?")
    page.click("#send")
    page.wait_for_function("document.querySelector('#chatlog').innerText.includes('FAKE-PROVIDER reply')")
    check(True, "public chat: provider answer shown end to end (fake provider)")

    page.fill("#message", "delete all my files")
    page.click("#send")
    page.wait_for_timeout(800)
    log = page.inner_text("#chatlog").lower()
    check("approval" in log or "safe mode" in log, "dangerous request is gated, not answered by the model")

    page.fill("#message", "calculate ((((((9**100)**100)**100)**100)**100)**100)**100")
    page.click("#send")
    page.wait_for_timeout(1500)
    check(not page.is_disabled("#send"), "nested-power DoS input returns promptly; client stays usable")

    page.click("#loadtools")
    page.wait_for_function("document.querySelector('#toolstatus').textContent.length > 0")
    check("token" in page.inner_text("#toolstatus").lower(), "tool catalog asks for a token when missing")
    page.fill("#apitoken", "wrong-token")
    page.dispatch_event("#apitoken", "change")
    page.click("#loadtools")
    page.wait_for_timeout(800)
    check("unauthorized" in page.inner_text("#toolstatus").lower()
          and page.eval_on_selector_all("#toolname option", "o => o.filter(x => x.value).length") == 0,
          "wrong token is rejected and loads no tools")
    page.fill("#apitoken", TOKEN)
    page.dispatch_event("#apitoken", "change")
    page.click("#loadtools")
    page.wait_for_function("document.querySelectorAll('#toolname option').length > 0")
    check(True, "right token loads the tool catalog")
    page.click("#quickcalc")
    page.click("#runtool")
    page.wait_for_function("document.querySelector('#toolresult').textContent.includes('600')")
    check(True, "tool run: calculator result (125+75)*3 = 600")

    page.set_input_files("#docfile", files=[{"name": "notes.txt", "mimeType": "text/plain", "buffer": b"JARVIS document test line"}])
    page.click("#extractbtn")
    page.wait_for_function("document.querySelector('#docresult').textContent.includes('JARVIS document test line')")
    check(True, "document extract shows file text")

    check(page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1"), "no horizontal scroll at 390px")
    check(not errors, "no uncaught JavaScript errors" + (": " + "; ".join(errors) if errors else ""))
    browser.close()

for srv in (provider, gateway):
    srv.shutdown()
if os.path.exists(MEM):
    os.unlink(MEM)
sys.exit(1 if failed else 0)
