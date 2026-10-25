"""Static and Node checks for the Excel add-in. These do NOT run inside a real Excel host."""
import shutil
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "scripts"))
import make_excel_manifest as gen

ROOT = Path(__file__).resolve().parent
NS = {"o": "http://schemas.microsoft.com/office/appforoffice/1.1"}


class ManifestTests(unittest.TestCase):
    def test_template_structure(self):
        import uuid
        root = ET.parse(ROOT / "excel-addin" / "manifest.xml").getroot()
        uuid.UUID(root.find("o:Id", NS).text)
        self.assertEqual(root.find("o:Hosts/o:Host", NS).get("Name"), "Workbook")
        for tag in ("Version", "ProviderName", "DefaultLocale", "DisplayName", "Description"):
            self.assertIsNotNone(root.find("o:" + tag, NS), tag)

    def test_write_permission_is_justified_by_the_task_pane(self):
        root = ET.parse(ROOT / "excel-addin" / "manifest.xml").getroot()
        pane = (ROOT / "excel-addin" / "taskpane.js").read_text(encoding="utf-8")
        writes = "range.values =" in pane
        self.assertEqual(root.find("o:Permissions", NS).text, "ReadWriteDocument" if writes else "ReadDocument")

    def test_generated_manifest_is_valid_and_placeholder_free(self):
        out = gen.build("https://my-jarvis.onrender.com/")
        self.assertNotIn("YOUR-JARVIS-SERVICE", out)
        root = ET.fromstring(out)
        self.assertEqual(root.find("o:DefaultSettings/o:SourceLocation", NS).get("DefaultValue"),
                         "https://my-jarvis.onrender.com/excel/taskpane.html")
        self.assertEqual(root.find("o:AppDomains/o:AppDomain", NS).text, "https://my-jarvis.onrender.com")

    def test_generator_rejects_unsafe_origins(self):
        for bad in ["http://x.example", "https://u:p@x.example", "https://x.example/path", "ftp://x", "nope", "https://x.example?a=1"]:
            with self.assertRaises(ValueError, msg=bad):
                gen.build(bad)

    def test_task_pane_contains_no_embedded_secrets_and_requires_https(self):
        pane = (ROOT / "excel-addin" / "taskpane.js").read_text(encoding="utf-8")
        for needle in ("AIza", "sk-", "Bearer eyJ"):
            self.assertNotIn(needle, pane)
        self.assertIn("https:", pane)


@unittest.skipUnless(shutil.which("node"), "node not installed")
class JavaScriptSyntax(unittest.TestCase):
    def test_taskpane_syntax(self):
        result = subprocess.run(["node", "--check", str(ROOT / "excel-addin" / "taskpane.js")], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
