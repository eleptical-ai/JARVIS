import tempfile
import unittest
from pathlib import Path

from desktop.windows_tools import launch_app, open_website, tool_catalog, inspect_office_file, update_excel_cell


class WindowsToolTests(unittest.TestCase):
    def test_launch_requires_confirmation(self):
        result = launch_app("notepad", confirmed=False)
        self.assertEqual(result["status"], "approval_required")

    def test_unknown_app_rejected(self):
        with self.assertRaises(ValueError):
            launch_app("powershell", confirmed=True)

    def test_website_allow_list(self):
        result = open_website("https://github.com", confirmed=False)
        self.assertEqual(result["status"], "approval_required")
        with self.assertRaises(ValueError):
            open_website("https://example.com", confirmed=True)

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
            preview = update_excel_cell(str(path), "Sheet1", "A1", "after", confirmed=False)
            self.assertEqual(preview["status"], "approval_required")
            self.assertEqual(openpyxl.load_workbook(path, data_only=True)["Sheet1"]["A1"].value, "before")
            result = update_excel_cell(str(path), "Sheet1", "A1", "after", confirmed=True)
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
            update_excel_cell(str(path), "Sheet", "A1", "=1+1", confirmed=True)
            saved = openpyxl.load_workbook(path, data_only=False)
            self.assertEqual(saved["Sheet"]["A1"].value, "'=1+1")
            saved.close()

    def test_catalog_is_explicit(self):
        names = {item["name"] for item in tool_catalog()}
        self.assertEqual(names, {"launch_app", "keyboard_shortcut", "open_website", "inspect_office_file", "update_excel_cell", "ocr_image"})


if __name__ == "__main__":
    unittest.main()
