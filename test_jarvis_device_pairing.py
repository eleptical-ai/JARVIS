"""Regression tests for JARVIS consent-based device pairing."""
import json
import tempfile
import unittest
from pathlib import Path

from jarvis_device_pairing import DevicePairingRegistry, PairingError


class DevicePairingTests(unittest.TestCase):
    def setUp(self):
        self.now = [1000.0]
        self.registry = DevicePairingRegistry(clock=lambda: self.now[0])

    def test_pairing_code_is_one_use_and_capabilities_are_explicit(self):
        issued = self.registry.create_pairing_code(["app_launch", "ui_automation"], approved_capabilities=["app_launch"])
        paired = self.registry.pair_device(
            issued["code"], "My Android", "android",
        )
        self.assertEqual(paired["capabilities"], ["app_launch"])
        with self.assertRaisesRegex(PairingError, "expired_or_invalid"):
            self.registry.pair_device(issued["code"], "Again", "android")

    def test_unrequested_capability_cannot_be_granted(self):
        issued = self.registry.create_pairing_code(["app_launch"], approved_capabilities=["app_launch"])
        with self.assertRaisesRegex(PairingError, "capability_not_requested"):
            self.registry.pair_device(issued["code"], "Laptop", "windows")

    def test_pairing_client_cannot_grant_itself_unapproved_capabilities(self):
        issued = self.registry.create_pairing_code(
            ["app_launch", "clipboard_read"], approved_capabilities=["app_launch"]
        )
        paired = self.registry.pair_device(issued["code"], "Phone", "android")
        self.assertEqual(paired["capabilities"], ["app_launch"])
        with self.assertRaisesRegex(PairingError, "capability_not_granted"):
            self.registry.authenticate_device(paired["device_id"], paired["credential"], "clipboard_read")

    def test_device_credential_and_capability_scope_are_enforced(self):
        issued = self.registry.create_pairing_code(["app_launch"], approved_capabilities=["app_launch"])
        paired = self.registry.pair_device(issued["code"], "Laptop", "windows")
        with self.assertRaisesRegex(PairingError, "credential_invalid"):
            self.registry.authenticate_device(paired["device_id"], "wrong")
        with self.assertRaisesRegex(PairingError, "capability_not_granted"):
            self.registry.authenticate_device(paired["device_id"], paired["credential"],
                                              "clipboard_read")
        result = self.registry.authenticate_device(paired["device_id"],
                                                   paired["credential"], "app_launch")
        self.assertEqual(result["name"], "Laptop")

    def test_expired_pairing_code_is_rejected(self):
        issued = self.registry.create_pairing_code()
        self.now[0] += 301
        with self.assertRaisesRegex(PairingError, "expired_or_invalid"):
            self.registry.pair_device(issued["code"], "Phone", "android")

    def test_revocation_invalidates_credentials_and_clears_scopes(self):
        issued = self.registry.create_pairing_code(["app_launch"], approved_capabilities=["app_launch"])
        paired = self.registry.pair_device(issued["code"], "Phone", "android")
        revoked = self.registry.revoke_device(paired["device_id"])
        self.assertTrue(revoked["revoked"])
        self.assertEqual(revoked["capabilities"], [])
        with self.assertRaisesRegex(PairingError, "revoked_or_unknown"):
            self.registry.authenticate_device(paired["device_id"], paired["credential"])

    def test_persistent_registry_round_trip_does_not_store_plaintext_credential(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "devices.json"
            registry = DevicePairingRegistry(path)
            issued = registry.create_pairing_code(["media_control"], approved_capabilities=["media_control"])
            paired = registry.pair_device(issued["code"], "Phone", "android",
                                          approved_capabilities=["media_control"])
            raw = path.read_text(encoding="utf-8")
            self.assertNotIn(paired["credential"], raw)
            restored = DevicePairingRegistry(path)
            result = restored.authenticate_device(paired["device_id"],
                                                   paired["credential"], "media_control")
            self.assertEqual(result["platform"], "android")

    def test_invalid_platform_and_unknown_capability_fail_closed(self):
        issued = self.registry.create_pairing_code()
        with self.assertRaisesRegex(PairingError, "platform_unsupported"):
            self.registry.pair_device(issued["code"], "Phone", "ios")
        with self.assertRaisesRegex(PairingError, "capabilities_unsupported"):
            self.registry.create_pairing_code(["shell"])

    def test_device_names_accept_normal_text_and_reject_control_characters(self):
        issued = self.registry.create_pairing_code()
        paired = self.registry.pair_device(issued["code"], "My Laptop", "windows")
        self.assertEqual(paired["name"], "My Laptop")
        issued = self.registry.create_pairing_code()
        with self.assertRaisesRegex(PairingError, "device_name_invalid"):
            self.registry.pair_device(issued["code"], "Bad\nName", "windows")

    def test_oversized_device_credentials_are_rejected_before_hashing(self):
        with self.assertRaisesRegex(PairingError, "credential_invalid"):
            self.registry.authenticate_device("not-a-device", "x" * 513)

    def test_device_listing_never_exposes_credential_hash(self):
        issued = self.registry.create_pairing_code()
        paired = self.registry.pair_device(issued["code"], "Phone", "android")
        listed = self.registry.list_devices()[0]
        self.assertEqual(listed["device_id"], paired["device_id"])
        self.assertNotIn("credential", json.dumps(listed))
        self.assertNotIn("credential_hash", listed)


if __name__ == "__main__":
    unittest.main()
