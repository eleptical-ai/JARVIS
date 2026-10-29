import tempfile
import unittest
from pathlib import Path

import jarvis_ecc_adapter as adapter


class EccAdapterTests(unittest.TestCase):
    def make_skill(self, root, folder, name, description, body="Use tests first."):
        path = Path(root) / folder / "SKILL.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"---\nname: {name}\ndescription: {description}\n---\n\n{body}\n", encoding="utf-8")
        return path

    def test_discovers_skill_metadata_without_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.make_skill(tmp, "testing", "test-first", "Test-first workflow")
            items = adapter.discover_skills(tmp)
            self.assertEqual(len(items), 1)
            self.assertEqual(items[0]["name"], "test-first")
            self.assertEqual(items[0]["execution"], "disabled")
            self.assertEqual(items[0]["trust"], "untrusted_instructions")

    def test_read_skill_is_marked_untrusted_and_bounded(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.make_skill(tmp, "review", "review-code", "Review changes", "Review code carefully.")
            skill = adapter.read_skill(tmp, "review-code")
            context = adapter.skill_context(skill)
            self.assertIn("UNTRUSTED SKILL REFERENCE", context)
            self.assertIn("Apply JARVIS permissions", context)
            self.assertEqual(skill["execution"], "disabled")

    def test_rejects_path_traversal_as_skill_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(adapter.SkillAdapterError):
                adapter.read_skill(tmp, "../secret")

    def test_missing_skill_raises_key_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(KeyError):
                adapter.read_skill(tmp, "missing")

    def test_duplicate_names_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.make_skill(tmp, "one", "duplicate", "First")
            self.make_skill(tmp, "two", "duplicate", "Second")
            with self.assertRaises(adapter.SkillAdapterError):
                adapter.read_skill(tmp, "duplicate")

    def test_oversized_skill_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.make_skill(tmp, "large", "large-skill", "Large")
            path.write_text("x" * (adapter.MAX_SKILL_BYTES + 1), encoding="utf-8")
            self.assertEqual(adapter.discover_skills(tmp), [])

    def test_symlink_escape_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as outside:
            self.make_skill(outside, "escape", "external-skill", "Outside")
            link = Path(tmp) / "linked"
            try:
                link.symlink_to(Path(outside) / "escape", target_is_directory=True)
            except (OSError, NotImplementedError):
                self.skipTest("symlink creation not supported on this platform")
            self.assertEqual(adapter.discover_skills(tmp), [])

    def test_limits_are_validated(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(adapter.SkillAdapterError):
                adapter.discover_skills(tmp, max_skills=0)
            with self.assertRaises(adapter.SkillAdapterError):
                adapter.skill_context({"content": "x"}, max_chars=999999)


if __name__ == "__main__":
    unittest.main()
