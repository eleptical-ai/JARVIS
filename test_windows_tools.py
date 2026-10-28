import tempfile
import unittest
from pathlib import Path

import json
import os
import sys
import types
from unittest import mock

from desktop import windows_tools as wt
from desktop.windows_tools import (ApprovalError, launch_app, open_website, keyboard_shortcut, tool_catalog,
                                   inspect_office_file, update_excel_cell)


class WindowsToolTests(unittest.TestCase):
    def test_launch_requires_confirmation(self):
        result = launch_app("notepad")
        self.assertEqual(result["status"], "approval_required")
        self.assertTrue(result["approval_token"])

    def test_unknown_app_rejected(self):
        with self.assertRaises(ValueError):
            launch_app("powershell")

    def test_website_allow_list(self):
        result = open_website("https://github.com")
        self.assertEqual(result["status"], "approval_required")
        with self.assertRaises(ValueError):
            open_website("https://example.com")

    def test_office_inspection_text(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "note.txt"
            path.write_text("JARVIS test", encoding="utf-8")
            result = inspect_office_file(str(path))
            self.assertEqual(result["preview"], "JARVIS test")

    def test_excel_edit_requires_confirmation_and_creates_backup(self):
        try:
            import openpyxl
        except ImportError:
            self.skipTest("openpyxl not installed")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "book.xlsx"
            book = openpyxl.Workbook()
            book.active.title = "Sheet1"
            book.active["A1"] = "before"
            book.save(path)
            book.close()
            preview = update_excel_cell(str(path), "Sheet1", "A1", "after")
            self.assertEqual(preview["status"], "approval_required")
            self.assertEqual(openpyxl.load_workbook(path, data_only=True)["Sheet1"]["A1"].value, "before")
            result = update_excel_cell(str(path), "Sheet1", "A1", "after", approval_token=preview["approval_token"])
            self.assertEqual(result["status"], "completed")
            self.assertTrue(Path(result["backup"]).is_file())
            saved = openpyxl.load_workbook(path, data_only=True)
            self.assertEqual(saved["Sheet1"]["A1"].value, "after")
            saved.close()

    def test_excel_formula_like_input_is_stored_as_text(self):
        try:
            import openpyxl
        except ImportError:
            self.skipTest("openpyxl not installed")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "book.xlsx"
            book = openpyxl.Workbook()
            book.save(path)
            book.close()
            preview = update_excel_cell(str(path), "Sheet", "A1", "=1+1")
            update_excel_cell(str(path), "Sheet", "A1", "=1+1", approval_token=preview["approval_token"])
            saved = openpyxl.load_workbook(path, data_only=False)
            self.assertEqual(saved["Sheet"]["A1"].value, "'=1+1")
            saved.close()

    def test_catalog_is_explicit(self):
        names = {item["name"] for item in tool_catalog()}
        self.assertEqual(names, {"launch_app", "keyboard_shortcut", "open_website", "inspect_office_file", "update_excel_cell", "ocr_image"})


class ApprovalAndAuditTests(unittest.TestCase):
    """Two-step approval: a preview issues a one-time token bound to the exact arguments."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.audit_file = Path(self.dir.name) / "audit.jsonl"
        self.env = mock.patch.dict(os.environ, {"JARVIS_AUDIT_FILE": str(self.audit_file)})
        self.env.start()
        wt._approvals.clear()

    def tearDown(self):
        self.env.stop()
        self.dir.cleanup()

    def events(self):
        if not self.audit_file.exists():
            return []
        return [json.loads(line) for line in self.audit_file.read_text(encoding="utf-8").splitlines()]

    def test_boolean_confirmation_api_is_gone(self):
        with self.assertRaises(TypeError):
            launch_app("notepad", confirmed=True)

    def test_missing_or_garbage_token_is_rejected(self):
        for bad in ("", "not-a-token", "x" * 500):
            with self.assertRaises(ApprovalError, msg=bad):
                launch_app("notepad", approval_token=bad)

    def test_token_is_single_use(self):
        token = launch_app("notepad")["approval_token"]
        with mock.patch.object(wt, "_is_windows", return_value=True), mock.patch.object(wt.subprocess, "Popen") as popen:
            self.assertEqual(launch_app("notepad", approval_token=token)["status"], "completed")
            popen.assert_called_once()
            with self.assertRaises(ApprovalError) as cm:
                launch_app("notepad", approval_token=token)
            self.assertEqual(cm.exception.reason, "unknown_or_already_used")
            popen.assert_called_once()

    def test_token_for_one_action_cannot_authorise_another(self):
        token = launch_app("notepad")["approval_token"]
        with mock.patch.object(wt, "_is_windows", return_value=True), mock.patch.object(wt.subprocess, "Popen") as popen:
            with self.assertRaises(ApprovalError) as cm:
                launch_app("calculator", approval_token=token)
            self.assertEqual(cm.exception.reason, "arguments_changed_since_preview")
            popen.assert_not_called()
            with self.assertRaises(ApprovalError):  # the mismatched attempt burned the token
                launch_app("notepad", approval_token=token)

    def test_token_cannot_cross_tools(self):
        token = open_website("https://github.com")["approval_token"]
        with self.assertRaises(ApprovalError):
            launch_app("notepad", approval_token=token)

    def test_token_expires(self):
        token = launch_app("notepad")["approval_token"]
        real = wt.time.monotonic()
        with mock.patch.object(wt.time, "monotonic", return_value=real + wt.APPROVAL_TTL_SECONDS + 1):
            with self.assertRaises(ApprovalError) as cm:
                launch_app("notepad", approval_token=token)
        self.assertEqual(cm.exception.reason, "expired")

    def test_pending_approvals_are_bounded(self):
        for _ in range(wt.MAX_PENDING_APPROVALS + 20):
            launch_app("notepad")
        self.assertLessEqual(len(wt._approvals), wt.MAX_PENDING_APPROVALS)

    def test_website_url_is_bound_to_the_token(self):
        token = open_website("https://github.com")["approval_token"]
        with mock.patch.object(wt.webbrowser, "open", return_value=True) as opened:
            with self.assertRaises(ApprovalError):
                open_website("https://www.google.com", approval_token=token)
            opened.assert_not_called()
        token = open_website("https://github.com")["approval_token"]
        with mock.patch.object(wt.webbrowser, "open", return_value=True) as opened:
            self.assertEqual(open_website("https://github.com", approval_token=token)["status"], "completed")
            opened.assert_called_once()

    def test_keyboard_shortcut_flow_with_fake_pyautogui(self):
        fake = types.SimpleNamespace(FAILSAFE=False, hotkey=mock.Mock())
        with mock.patch.object(wt, "_is_windows", return_value=True), mock.patch.dict(sys.modules, {"pyautogui": fake}):
            token = keyboard_shortcut("Ctrl+S")["approval_token"]
            fake.hotkey.assert_not_called()  # preview sends nothing
            with self.assertRaises(ApprovalError):
                keyboard_shortcut("ctrl+c", approval_token=token)
            fake.hotkey.assert_not_called()
            token = keyboard_shortcut("Ctrl+S")["approval_token"]
            self.assertEqual(keyboard_shortcut("ctrl+s", approval_token=token)["status"], "completed")
            fake.hotkey.assert_called_once_with("ctrl", "s", interval=0.08)
            with self.assertRaises(ValueError):
                keyboard_shortcut("alt+f4")

    def test_excel_edit_rejects_changed_arguments_and_changed_file(self):
        try:
            import openpyxl
        except ImportError:
            self.skipTest("openpyxl not installed")
        path = Path(self.dir.name) / "book.xlsx"
        book = openpyxl.Workbook()
        book.active.title = "S"
        book.active["A1"] = "orig"
        book.save(path)
        book.close()
        token = update_excel_cell(str(path), "S", "A1", "safe")["approval_token"]
        with self.assertRaises(ApprovalError):  # different value than previewed
            update_excel_cell(str(path), "S", "A1", "malicious", approval_token=token)
        token = update_excel_cell(str(path), "S", "A1", "safe")["approval_token"]
        os.utime(path, ns=(1, 1))  # the file changed after the preview
        with self.assertRaises(ApprovalError) as cm:
            update_excel_cell(str(path), "S", "A1", "safe", approval_token=token)
        self.assertEqual(cm.exception.reason, "arguments_changed_since_preview")
        saved = openpyxl.load_workbook(path)
        self.assertEqual(saved["S"]["A1"].value, "orig")
        saved.close()
        self.assertEqual([p for p in Path(self.dir.name).glob("*.jarvis-backup-*")], [])

    def test_audit_log_records_the_full_lifecycle_without_leaking_values(self):
        try:
            import openpyxl
        except ImportError:
            self.skipTest("openpyxl not installed")
        path = Path(self.dir.name) / "private.xlsx"
        book = openpyxl.Workbook()
        book.active.title = "S"
        book.save(path)
        book.close()
        secret = "PRIVATE-SALARY-12345"
        token = update_excel_cell(str(path), "S", "B2", secret)["approval_token"]
        with self.assertRaises(ApprovalError):
            update_excel_cell(str(path), "S", "B2", secret, approval_token="bogus")
        update_excel_cell(str(path), "S", "B2", secret, approval_token=token)
        with self.assertRaises(ValueError):
            launch_app("powershell")
        kinds = [e["event"] for e in self.events()]
        self.assertEqual(kinds, ["preview", "denied", "approved", "executed", "denied"])
        self.assertNotIn(secret, self.audit_file.read_text(encoding="utf-8"))
        executed = [e for e in self.events() if e["event"] == "executed"][0]
        self.assertEqual((executed["file"], executed["cell"], executed["new_value_chars"]), ("private.xlsx", "B2", len(secret)))
        self.assertTrue(all("ts" in e for e in self.events()))

    def test_unwritable_audit_location_never_breaks_a_tool(self):
        blocker = Path(self.dir.name) / "a-file"
        blocker.write_text("x", encoding="utf-8")  # its "child" path can never be created
        with mock.patch.dict(os.environ, {"JARVIS_AUDIT_FILE": str(blocker / "audit.jsonl")}):
            self.assertEqual(launch_app("notepad")["status"], "approval_required")

    def test_audit_file_is_rotated_when_large(self):
        self.audit_file.write_text("x" * (wt.AUDIT_MAX_BYTES + 10), encoding="utf-8")
        launch_app("notepad")
        self.assertTrue(self.audit_file.with_name("audit.jsonl.1").exists())
        self.assertLess(self.audit_file.stat().st_size, 2000)

    def test_non_windows_execution_is_refused_after_a_valid_approval(self):
        token = launch_app("notepad")["approval_token"]
        with mock.patch.object(wt, "_is_windows", return_value=False), mock.patch.object(wt.subprocess, "Popen") as popen:
            with self.assertRaises(RuntimeError):
                launch_app("notepad", approval_token=token)
            popen.assert_not_called()


class DesktopClientWiringTests(unittest.TestCase):
    """STATIC check (the Tk GUI is not started): callers must use the two-step token flow."""

    def test_gui_uses_preview_tokens_not_a_boolean_flag(self):
        source = Path(__file__).with_name("desktop").joinpath("jarvis_desktop.py").read_text(encoding="utf-8")
        self.assertNotIn("confirmed=", source)
        self.assertEqual(source.count("approval_token=preview['approval_token']"), 4)
        self.assertNotIn("\\\\n", source)  # dialogs must contain real newlines, not a literal backslash-n


if __name__ == "__main__":
    unittest.main()
