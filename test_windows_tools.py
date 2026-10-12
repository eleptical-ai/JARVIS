import tempfile
import unittest
from pathlib import Path

from desktop.windows_tools import launch_app, open_website, tool_catalog, inspect_office_file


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

    def test_catalog_is_explicit(self):
        names = {item["name"] for item in tool_catalog()}
        self.assertEqual(names, {"launch_app", "open_website", "inspect_office_file", "ocr_image"})


if __name__ == "__main__":
    unittest.main()
