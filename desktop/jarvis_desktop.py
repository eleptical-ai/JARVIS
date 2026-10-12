"""Small Windows-friendly JARVIS desktop chat client; standard library only."""
import json
import os
import threading
import tkinter as tk
from tkinter import scrolledtext
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

DEFAULT_SERVER = os.environ.get("JARVIS_SERVER_URL", "https://jarvis-cloud-0s16.onrender.com").rstrip("/")


class JarvisDesktop:
    def __init__(self, root):
        self.root = root
        root.title("JARVIS Desktop")
        root.geometry("760x620")
        root.minsize(520, 420)
        self.server = tk.StringVar(value=DEFAULT_SERVER)
        self.message = tk.StringVar()
        tk.Label(root, text="JARVIS • Personal AI", font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=12, pady=(12, 4))
        bar = tk.Frame(root); bar.pack(fill="x", padx=12)
        tk.Label(bar, text="Server").pack(side="left")
        tk.Entry(bar, textvariable=self.server).pack(side="left", fill="x", expand=True, padx=8)
        self.status = tk.Label(root, text="Ready", anchor="w"); self.status.pack(fill="x", padx=12, pady=4)
        self.log = scrolledtext.ScrolledText(root, wrap="word", state="disabled", font=("Segoe UI", 10))
        self.log.pack(fill="both", expand=True, padx=12, pady=8)
        row = tk.Frame(root); row.pack(fill="x", padx=12, pady=(0, 12))
        entry = tk.Entry(row, textvariable=self.message, font=("Segoe UI", 11))
        entry.pack(side="left", fill="x", expand=True, padx=(0, 8)); entry.bind("<Return>", lambda _e: self.send())
        tk.Button(row, text="Send", command=self.send, width=10).pack(side="right")
        self.entry = entry
        self.write("JARVIS", "Type a message. This client uses the server's public-chat endpoint.")

    def write(self, who, text):
        self.log.configure(state="normal")
        self.log.insert("end", f"{who}: {text}\n\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def send(self):
        message = self.message.get().strip()
        server = self.server.get().strip().rstrip("/")
        if not message or not server: return
        self.message.set("")
        self.write("You", message)
        self.status.configure(text="JARVIS is thinking…")
        threading.Thread(target=self.request, args=(server, message), daemon=True).start()

    def request(self, server, message):
        try:
            data = json.dumps({"message": message}).encode("utf-8")
            req = Request(server + "/api/public-chat", data=data, headers={"Content-Type": "application/json"}, method="POST")
            with urlopen(req, timeout=45) as response:
                payload = json.loads(response.read().decode("utf-8"))
            answer = str(payload.get("answer") or payload.get("message") or payload)
            self.root.after(0, self.write, "JARVIS", answer)
            self.root.after(0, self.status.configure, {"text": "Done"})
        except HTTPError as exc:
            try: detail = json.loads(exc.read().decode("utf-8")).get("message", f"HTTP {exc.code}")
            except Exception: detail = f"HTTP {exc.code}"
            self.root.after(0, self.status.configure, {"text": "Request failed"})
            self.root.after(0, self.write, "System", detail)
        except (URLError, TimeoutError, ValueError) as exc:
            self.root.after(0, self.status.configure, {"text": "Connection failed"})
            self.root.after(0, self.write, "System", f"Could not reach JARVIS server: {exc}")


if __name__ == "__main__":
    root = tk.Tk()
    JarvisDesktop(root)
    root.mainloop()
