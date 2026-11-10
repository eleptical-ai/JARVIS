import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock

from jarvis_external_repository_suite import (
    build_agent_browser_args, get_repository_resource, list_repository_resources,
    load_local_agent_skills, run_agent_browser,
)


class ExternalRepositorySuiteTests(unittest.TestCase):
    def test_catalog_contains_exactly_eleven_unique_repositories(self):
        entries = list_repository_resources()
        self.assertEqual(len(entries), 11)
        self.assertEqual(len({item.repo for item in entries}), 11)

    def test_license_notes_call_out_separate_model_and_curriculum_rights(self):
        self.assertIn("model weights", get_repository_resource("debpalash/VoiceStudio").license_note)
        self.assertIn("curriculum", get_repository_resource("freeCodeCamp/freeCodeCamp").license_note)
        self.assertIn("other licenses", get_repository_resource("torvalds/linux").license_note)

    def test_unknown_repository_rejected(self):
        with self.assertRaises(KeyError):
            get_repository_resource("unknown/project")

    def test_skill_loader_reads_only_valid_bounded_skill_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            good = root / "good"
            good.mkdir()
            (good / "SKILL.md").write_text(
                "---\nname: safe-skill\ndescription: A safe test skill\n---\n# Instructions\nDo not execute scripts.",
                encoding="utf-8")
            bad = root / "bad"
            bad.mkdir()
            (bad / "SKILL.md").write_text("not frontmatter", encoding="utf-8")
            loaded = load_local_agent_skills(root)
            self.assertEqual(len(loaded), 1)
            self.assertEqual(loaded[0]["name"], "safe-skill")
            self.assertIn("untrusted", loaded[0]["trust"])

    def test_skill_loader_rejects_bad_limits(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                load_local_agent_skills(temp, max_skills=0)

    def test_browser_requires_approval_and_domain_allowlist(self):
        with self.assertRaises(PermissionError):
            build_agent_browser_args("snapshot")
        with self.assertRaises(PermissionError):
            build_agent_browser_args("open", url="https://example.com",
                                     allowed_domains={"example.com"}, approved=True) if False else build_agent_browser_args(
                                         "open", url="https://example.com", allowed_domains={"other.com"}, approved=True)
        self.assertEqual(build_agent_browser_args(
            "open", url="https://docs.example.com/a", allowed_domains={"example.com"}, approved=True),
            ["open", "https://docs.example.com/a"])

    def test_browser_rejects_local_and_unapproved_destinations(self):
        for url in ("http://example.com", "https://localhost", "https://127.0.0.1",
                    "https://user:pass@example.com", "https://example.net"):
            with self.subTest(url=url):
                with self.assertRaises((ValueError, PermissionError)):
                    build_agent_browser_args("open", url=url,
                        allowed_domains={"example.com"}, approved=True)

    def test_browser_never_accepts_arbitrary_cli_action(self):
        with self.assertRaises(ValueError):
            build_agent_browser_args("eval", approved=True)

    @patch("jarvis_external_repository_suite.subprocess.run")
    def test_browser_executes_fixed_argv_without_shell(self, run):
        run.return_value = Mock(returncode=0, stdout="snapshot", stderr="")
        result = run_agent_browser("snapshot", approved=True)
        self.assertEqual(result["stdout"], "snapshot")
        self.assertEqual(run.call_args.kwargs["shell"], False)
        self.assertEqual(run.call_args.args[0], ["agent-browser", "snapshot", "-i"])


if __name__ == "__main__":
    unittest.main()
