import os
import unittest
from unittest.mock import patch

import jarvis_sms_gateway as sms


class SmsGatewayTests(unittest.TestCase):
    def setUp(self):
        self.env = patch.dict(os.environ, {
            "TWILIO_ACCOUNT_SID": "AC" + "a" * 32,
            "TWILIO_AUTH_TOKEN": "test-token",
        })
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_owned_numbers_returns_minimal_metadata(self):
        with patch.object(sms, "_get", return_value={"incoming_phone_numbers": [
            {"phone_number": "+14155550123", "friendly_name": "JARVIS", "capabilities": {"sms": True}}
        ]}):
            result = sms.owned_numbers()
        self.assertEqual(result["count"], 1)
        self.assertTrue(result["numbers"][0]["capabilities"]["sms"])

    def test_inbox_rejects_number_not_owned(self):
        with patch.object(sms, "_get", return_value={"incoming_phone_numbers": []}):
            with self.assertRaisesRegex(ValueError, "not owned"):
                sms.inbox({"phone_number": "+14155550123"})

    def test_inbox_returns_only_inbound_for_exact_owned_number(self):
        def fake_get(path, params=None):
            if path.endswith("IncomingPhoneNumbers.json"):
                return {"incoming_phone_numbers": [{"phone_number": "+14155550123"}]}
            return {"messages": [
                {"sid": "SM1", "direction": "inbound", "to": "+14155550123", "from": "+14155550000", "body": "hello"},
                {"sid": "SM2", "direction": "outbound-api", "to": "+14155550123", "body": "ignored"},
                {"sid": "SM3", "direction": "inbound", "to": "+14155550999", "body": "ignored"},
            ]}
        with patch.object(sms, "_get", side_effect=fake_get):
            result = sms.inbox({"phone_number": "+14155550123", "limit": 10})
        self.assertEqual([m["sid"] for m in result["messages"]], ["SM1"])
        self.assertTrue(result["read_only"])

    def test_invalid_phone_and_limit_rejected(self):
        with self.assertRaises(ValueError):
            sms.inbox({"phone_number": "555-0100"})
        with self.assertRaises(ValueError):
            sms.inbox({"phone_number": "+14155550123", "limit": 500})

    def test_missing_credentials_rejected(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "not configured"):
                sms.owned_numbers()


if __name__ == "__main__":
    unittest.main()
