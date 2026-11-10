import unittest

from jarvis_trending_integrations import (
    IntegrationStatus, enable_capability, get_capability, list_capabilities,
)


class TrendingIntegrationRegistryTests(unittest.TestCase):
    def test_all_ten_sources_are_catalogued(self):
        entries = list_capabilities()
        self.assertEqual(len(entries), 10)
        self.assertEqual(len({entry.source_repo for entry in entries}), 10)

    def test_hookshot_is_not_misrepresented_as_ai_capability(self):
        item = get_capability("game_runtime_launcher")
        self.assertEqual(item.status, IntegrationStatus.EXCLUDED)
        with self.assertRaises(PermissionError):
            enable_capability(item.capability_id, user_approved=True)

    def test_approval_required_for_sensitive_capabilities(self):
        with self.assertRaises(PermissionError):
            enable_capability("public_username_audit")
        with self.assertRaises(RuntimeError):
            enable_capability("public_username_audit", user_approved=True)

    def test_no_capability_can_execute_without_adapter(self):
        for item in list_capabilities(include_excluded=False):
            with self.assertRaises((PermissionError, RuntimeError)):
                enable_capability(item.capability_id, user_approved=True)

    def test_unknown_capability_rejected(self):
        with self.assertRaises(KeyError):
            get_capability("unknown")


if __name__ == "__main__":
    unittest.main()
