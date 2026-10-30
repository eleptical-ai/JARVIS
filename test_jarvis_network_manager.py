import unittest
from unittest.mock import patch

import jarvis_network_manager as network


class NetworkManagerTests(unittest.TestCase):
    def test_status_online_when_any_fixed_probe_reachable(self):
        with patch.object(network, "_interfaces", return_value=[{"name": "wlan0", "index": 2, "kind": "wifi (name-based guess)"}]), \
             patch.object(network, "_local_route_address", return_value="192.0.2.10"), \
             patch.object(network, "_probe", side_effect=[
                 {"name": "Cloudflare TCP", "reachable": True, "latency_ms": 12.0},
                 {"name": "Google DNS TCP", "reachable": False, "latency_ms": None},
             ]):
            result = network.status()
        self.assertEqual(result["mode"], "online")
        self.assertTrue(result["internet_reachable"])
        self.assertFalse(result["credentials_collected"])

    def test_status_offline_does_not_claim_internet(self):
        with patch.object(network, "_interfaces", return_value=[]), \
             patch.object(network, "_local_route_address", return_value=None), \
             patch.object(network, "_probe", return_value={"name": "probe", "reachable": False, "latency_ms": None}):
            result = network.status()
        self.assertEqual(result["mode"], "offline_or_no_route")
        self.assertFalse(result["internet_reachable"])

    def test_local_network_without_public_probe_is_distinguished(self):
        with patch.object(network, "_interfaces", return_value=[{"name": "en0", "index": 1, "kind": "wired/other (name-based guess)"}]), \
             patch.object(network, "_local_route_address", return_value="192.0.2.5"), \
             patch.object(network, "_probe", return_value={"name": "probe", "reachable": False, "latency_ms": None}):
            result = network.status()
        self.assertEqual(result["mode"], "local_network_or_captive_portal")

    def test_probe_failure_is_bounded_and_non_throwing(self):
        with patch("socket.create_connection", side_effect=OSError("blocked")):
            result = network._probe("1.1.1.1", 443, "test")
        self.assertFalse(result["reachable"])
        self.assertIsNone(result["latency_ms"])

    def test_diagnostics_explains_offline_fallback(self):
        with patch.object(network, "status", return_value={"internet_reachable": False, "mode": "offline_or_no_route"}):
            result = network.diagnostics()
        self.assertIn("offline/local", result["recommendation"])
        self.assertIn("No tested public endpoint", result["diagnostic_summary"])


if __name__ == '__main__':
    unittest.main()
