"""Small Windows-friendly JARVIS desktop chat client; standard library only."""
import json
import os
import sys
from pathlib import Path
import threading
import tkinter as tk
from tkinter import scrolledtext, filedialog, messagebox, simpledialog

from windows_tools import launch_app, open_website, keyboard_shortcut, inspect_office_file, update_excel_cell, ocr_image

# Keep both direct script launches and PyInstaller builds able to import root-level modules.
PROJECT_ROOT = str(Path(__file__).resolve().parent.parent)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from jarvis_self_improvement import CATEGORIES, build_review, record_feedback
from jarvis_client_utils import normalize_server_url
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

DEFAULT_SERVER = os.environ.get("JARVIS_SERVER_URL", "https://jarvis-cloud-0s16.onrender.com").rstrip("/")


class JarvisDesktop:
    def __init__(self, root):
        self.root = root
        root.title("JARVIS Desktop")
        root.geometry("900x720")
        root.minsize(520, 420)
        self.server = tk.StringVar(value=DEFAULT_SERVER)
        self.message = tk.StringVar()
        tk.Label(root, text="JARVIS • Personal AI", font=("Segoe UI", 16, "bold")).pack(anchor="w", padx=12, pady=(12, 4))
        bar = tk.Frame(root); bar.pack(fill="x", padx=12)
        tk.Label(bar, text="Server").pack(side="left")
        tk.Entry(bar, textvariable=self.server).pack(side="left", fill="x", expand=True, padx=8)
        tools = tk.LabelFrame(root, text="Local tools • read-only by default", padx=8, pady=6)
        tools.pack(fill="x", padx=12, pady=4)
        tk.Button(tools, text="Open app", command=self.open_app).pack(side="left", padx=3)
        tk.Button(tools, text="Open website", command=self.open_site).pack(side="left", padx=3)
        tk.Button(tools, text="Keyboard shortcut", command=self.send_shortcut).pack(side="left", padx=3)
        tk.Button(tools, text="Inspect Excel/Word/CSV", command=self.inspect_file).pack(side="left", padx=3)
        tk.Button(tools, text="Edit Excel cell", command=self.edit_excel_cell).pack(side="left", padx=3)
        tk.Button(tools, text="OCR image", command=self.run_ocr).pack(side="left", padx=3)
        tk.Button(tools, text="Self-improvement", command=self.open_improvement_center).pack(side="left", padx=3)
        self.status = tk.Label(root, text="Ready", anchor="w"); self.status.pack(fill="x", padx=12, pady=4)
        self.log = scrolledtext.ScrolledText(root, wrap="word", state="disabled", font=("Segoe UI", 10))
        self.log.pack(fill="both", expand=True, padx=12, pady=8)
        row = tk.Frame(root); row.pack(fill="x", padx=12, pady=(0, 12))
        entry = tk.Entry(row, textvariable=self.message, font=("Segoe UI", 11))
        entry.pack(side="left", fill="x", expand=True, padx=(0, 8)); entry.bind("<Return>", lambda _e: self.send())
        tk.Button(row, text="Send", command=self.send, width=10).pack(side="right")
        self.entry = entry
        self.write("JARVIS", "Type a message. This client uses the server's public-chat endpoint.")

    def show_local_result(self, title, result):
        self.write(title, json.dumps(result, ensure_ascii=False, indent=2))
        self.status.configure(text=result.get("status", "Completed"))

    def open_app(self):
        alias = simpledialog.askstring("Open approved app", "Choose: notepad, calculator, paint, file explorer, task manager", parent=self.root)
        if not alias:
            return
        try:
            preview = launch_app(alias, confirmed=False)
            if preview.get("status") == "approval_required":
                if not messagebox.askyesno("Confirm action", f"Open {preview['app']} on this computer?", parent=self.root):
                    self.status.configure(text="Cancelled")
                    return
            self.show_local_result("Windows tool", launch_app(alias, confirmed=True))
        except Exception as exc:
            messagebox.showerror("Could not open app", str(exc), parent=self.root)

    def open_site(self):
        url = simpledialog.askstring("Open approved website", "HTTPS URL (allow-list only)", parent=self.root)
        if not url:
            return
        try:
            preview = open_website(url, confirmed=False)
            if preview.get("status") == "approval_required":
                if not messagebox.askyesno("Confirm action", f"Open this site?\n{preview['url']}", parent=self.root):
                    self.status.configure(text="Cancelled")
                    return
            self.show_local_result("Browser tool", open_website(url, confirmed=True))
        except Exception as exc:
            messagebox.showerror("Website not allowed", str(exc), parent=self.root)

    def send_shortcut(self):
        shortcut = simpledialog.askstring("Windows shortcut", "Choose: Ctrl+S, Ctrl+C, Ctrl+V, Ctrl+X, Ctrl+Z, Ctrl+Y, Ctrl+A, Ctrl+F, Alt+Tab, Win+E", parent=self.root)
        if not shortcut:
            return
        try:
            preview = keyboard_shortcut(shortcut, confirmed=False)
            if preview.get("status") == "approval_required":
                if not messagebox.askyesno("Confirm keyboard action",
                    f"Send {preview['shortcut']} to the currently focused window?", parent=self.root):
                    self.status.configure(text="Cancelled")
                    return
            self.show_local_result("Keyboard automation", keyboard_shortcut(shortcut, confirmed=True))
        except Exception as exc:
            messagebox.showerror("Keyboard automation unavailable", str(exc), parent=self.root)

    def inspect_file(self):
        path = filedialog.askopenfilename(parent=self.root, title="Select an Office/text file",
            filetypes=[("Supported documents", "*.xlsx *.xlsm *.csv *.docx *.txt *.md")])
        if not path:
            return
        self.status.configure(text="Inspecting file…")
        try:
            self.show_local_result("Document preview", inspect_office_file(path))
        except Exception as exc:
            messagebox.showerror("Document inspection failed", str(exc), parent=self.root)

    def edit_excel_cell(self):
        path = filedialog.askopenfilename(parent=self.root, title="Choose .xlsx workbook to edit",
            filetypes=[("Excel workbook", "*.xlsx")])
        if not path:
            return
        sheet = simpledialog.askstring("Excel sheet", "Exact worksheet name", parent=self.root)
        cell = simpledialog.askstring("Excel cell", "Cell address (e.g. B4)", parent=self.root)
        value = simpledialog.askstring("New cell value", "Enter value (stored as text)", parent=self.root)
        if sheet is None or cell is None or value is None:
            return
        try:
            preview = update_excel_cell(path, sheet, cell, value, confirmed=False)
            details = (f"Workbook: {preview['filename']}\\nSheet: {preview['sheet']}\\n"
                       f"Cell: {preview['cell']}\\nOld value: {preview['old_value']}\\n"
                       f"New value: {preview['new_value']}\\n\\nA timestamped backup will be created. Continue?")
            if not messagebox.askyesno("Confirm Excel edit", details, parent=self.root):
                self.status.configure(text="Excel edit cancelled")
                return
            self.show_local_result("Excel edit", update_excel_cell(path, sheet, cell, value, confirmed=True))
        except Exception as exc:
            messagebox.showerror("Excel edit failed", str(exc), parent=self.root)

    def run_ocr(self):
        path = filedialog.askopenfilename(parent=self.root, title="Select an image for OCR",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.tif *.tiff")])
        if not path:
            return
        language = simpledialog.askstring("OCR language", "Choose eng, hin, or eng+hin", initialvalue="eng+hin", parent=self.root)
        if language is None:
            return
        self.status.configure(text="Running OCR…")
        try:
            self.show_local_result("OCR result", ocr_image(path, language.strip().lower()))
        except Exception as exc:
            messagebox.showerror("OCR unavailable", str(exc), parent=self.root)

    def open_improvement_center(self):
        window = tk.Toplevel(self.root)
        window.title("JARVIS • Self-improvement")
        window.geometry("680x540")
        window.transient(self.root)

        tk.Label(window, text="Recursive self-improvement review",
                 font=("Segoe UI", 13, "bold")).pack(anchor="w", padx=12, pady=(12, 4))
        tk.Label(window, text=(
            "Cycle: feedback → review → suggested tests → human-approved code change. "
            "Feedback stays in a local file; this feature never edits code automatically. "
            "Do not enter passwords, API keys, tokens, or private documents."
        ), wraplength=640, justify="left").pack(anchor="w", padx=12, pady=(0, 8))

        category = tk.StringVar(value="accuracy")
        row = tk.Frame(window); row.pack(fill="x", padx=12)
        tk.Label(row, text="Category").pack(side="left")
        tk.OptionMenu(row, category, *CATEGORIES).pack(side="left", padx=8)

        tk.Label(window, text="What should JARVIS improve?").pack(anchor="w", padx=12, pady=(8, 2))
        entry = tk.Text(window, height=5, wrap="word")
        entry.pack(fill="x", padx=12)

        output = scrolledtext.ScrolledText(window, height=12, wrap="word", state="disabled")
        output.pack(fill="both", expand=True, padx=12, pady=8)

        def show_review():
            review = build_review()
            lines = [
                f"Improvement cycle / feedback entries: {review['cycle']}",
                "Local only: yes | Automatic code changes: no",
                "",
            ]
            if not review["suggestions"]:
                lines.append("No feedback recorded yet. Add a specific example above.")
            for item in review["suggestions"]:
                lines.append(f"{item['category'].title()} ({item['feedback_count']}): {item['suggestion']}")
            output.configure(state="normal")
            output.delete("1.0", "end")
            output.insert("1.0", "\\n".join(lines))
            output.configure(state="disabled")

        def save_entry():
            feedback = entry.get("1.0", "end").strip()
            try:
                saved = record_feedback(feedback, category.get())
            except ValueError as exc:
                messagebox.showwarning("Feedback not saved", str(exc), parent=window)
                return
            entry.delete("1.0", "end")
            show_review()
            self.status.configure(text=f"Local improvement feedback saved ({saved['count']})")

        buttons = tk.Frame(window); buttons.pack(fill="x", padx=12, pady=(0, 12))
        tk.Button(buttons, text="Save feedback locally", command=save_entry).pack(side="left")
        tk.Button(buttons, text="Review suggestions", command=show_review).pack(side="left", padx=8)
        show_review()

    def write(self, who, text):
        self.log.configure(state="normal")
        self.log.insert("end", f"{who}: {text}\n\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def send(self):
        message = self.message.get().strip()
        server = self.server.get().strip().rstrip("/")
        if not message or not server: return
        try:
            server = normalize_server_url(server)
            self.server.set(server)
        except ValueError as exc:
            messagebox.showwarning("Invalid server URL", str(exc), parent=self.root)
            return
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
