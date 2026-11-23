"""Tests for the Eleptical workflow's immutable, credential-safe actions."""

import re
import unittest
from pathlib import Path


class ElepticalWorkflowActionPinning(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parent / ".github" / "workflows" / "eleptical-execute.yml"
        cls.workflow = path.read_text(encoding="utf-8")

    def test_checkout_and_python_actions_use_verified_immutable_commits(self):
        checkout = "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1"
        setup_python = "actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7.1.0"
        self.assertEqual(self.workflow.count(checkout), 2)
        self.assertEqual(self.workflow.count(setup_python), 2)
        self.assertNotRegex(
            self.workflow,
            r"uses:\s*actions/(?:checkout|setup-python)@v(?:4|5)\b",
        )

    def test_every_checkout_disables_persistent_git_credentials(self):
        checkout_count = self.workflow.count("uses: actions/checkout@")
        self.assertEqual(checkout_count, 2)
        self.assertEqual(self.workflow.count("persist-credentials: false"), checkout_count)


if __name__ == "__main__":
    unittest.main(verbosity=2)
