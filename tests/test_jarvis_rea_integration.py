import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

import jarvis_rea_integration as rea


class ReaIntegrationTests(unittest.TestCase):
    def test_unknown_workflow_is_rejected(self):
        with self.assertRaises(ValueError):
            rea.analyze({"workflow": "shell", "target": "/tmp/sample.apk"})

    def test_relative_target_is_rejected(self):
        with patch.object(rea, "_executable", return_value="/usr/bin/rea"):
            with self.assertRaises(ValueError):
                rea.analyze({"workflow": "android_apk", "target": "sample.apk"})

    def test_status_reports_missing_cli(self):
        with patch.object(rea, "_executable", return_value=None):
            result = rea.status()
        self.assertFalse(result["available"])

    def test_android_analysis_uses_fixed_command_and_json(self):
        with tempfile.NamedTemporaryFile(suffix=".apk") as target:
            completed = Mock(returncode=0, stdout=json.dumps({"status": "ok"}), stderr="")
            with patch.object(rea, "_executable", return_value="/usr/bin/rea"), \
                 patch.object(rea.subprocess, "run", return_value=completed) as run:
                result = rea.analyze({"workflow": "android_apk", "target": str(Path(target.name).resolve())})
        self.assertEqual(result["status"], "completed")
        argv = run.call_args.args[0]
        self.assertEqual(argv[1], "inspect-android-package")
        self.assertIn("--json", argv)
        self.assertNotIn("--detail", argv)
        self.assertFalse(run.call_args.kwargs["shell"])
        self.assertEqual(run.call_args.kwargs["timeout"], rea.TIMEOUT_SECONDS)

    def test_large_json_output_is_rejected(self):
        with tempfile.NamedTemporaryFile(suffix=".apk") as target:
            completed = Mock(returncode=0, stdout=" " * (rea.MAX_OUTPUT_BYTES + 1), stderr="")
            with patch.object(rea, "_executable", return_value="/usr/bin/rea"), \
                 patch.object(rea.subprocess, "run", return_value=completed):
                with self.assertRaisesRegex(RuntimeError, "rea_output_too_large"):
                    rea.analyze({"workflow": "android_apk", "target": str(Path(target.name).resolve())})


if __name__ == "__main__":
    unittest.main()
