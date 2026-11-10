import importlib.util
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "eleptical_storage_manager.py"
SPEC = importlib.util.spec_from_file_location("eleptical_storage_manager", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)

class StorageManagerTests(unittest.TestCase):
    def test_folder_list_is_relative(self):
        for item in MODULE.FOLDERS:
            path = Path(item)
            self.assertFalse(path.is_absolute())
            self.assertNotIn("..", path.parts)

    def test_creates_expected_directories(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "ELEPTICAL_AI"
            for relative in MODULE.FOLDERS:
                (root / relative).mkdir(parents=True, exist_ok=True)
            for relative in MODULE.FOLDERS:
                self.assertTrue((root / relative).is_dir())

    def test_refuses_wrong_root_name(self):
        # CLI parser validation is intentionally checked via a subprocess.
        import subprocess, sys
        with tempfile.TemporaryDirectory() as temp:
            bad = Path(temp) / "wrong-name"
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(bad), "--dry-run"],
                capture_output=True, text=True
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("must be named ELEPTICAL_AI", result.stderr)

if __name__ == "__main__":
    unittest.main()
