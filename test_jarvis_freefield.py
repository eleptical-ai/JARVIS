import os
import unittest
from unittest.mock import patch

import jarvis_freefield as freefield


class FreefieldAdapterTests(unittest.TestCase):
    def test_requires_configuration(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "freefield_not_configured"):
                freefield.catalog()

    def test_requires_token(self):
        with patch.dict(os.environ, {"JARVIS_FREEFIELD_BASE_URL": "https://example.modal.run"}, clear=True):
            with self.assertRaisesRegex(RuntimeError, "freefield_token_not_configured"):
                freefield.status()

    def test_rejects_non_tls_remote_url(self):
        with patch.dict(os.environ, {"JARVIS_FREEFIELD_BASE_URL": "http://example.com", "JARVIS_FREEFIELD_TOKEN": "secret"}, clear=True):
            with self.assertRaises(ValueError):
                freefield.catalog()

    def test_allows_loopback_http(self):
        with patch.dict(os.environ, {"JARVIS_FREEFIELD_BASE_URL": "http://127.0.0.1:8000", "JARVIS_FREEFIELD_TOKEN": "secret"}, clear=True):
            self.assertEqual(freefield._configuration()[0], "http://127.0.0.1:8000")

    def test_catalog_is_read_only_and_sanitized(self):
        payload = {"apps": [{"id": "create-image", "name": "Create Image", "status": "ready",
                             "runnable": True, "summary": "image", "models": [], "section": "image"}]}
        with patch.object(freefield, "_get", return_value=payload) as get:
            result = freefield.catalog()
        get.assert_called_once_with("/api/apps", freefield.MAX_CATALOG_BYTES)
        self.assertFalse(result["execution_enabled"])
        self.assertEqual(result["apps"][0]["id"], "create-image")

    def test_status_uses_passive_endpoint(self):
        with patch.object(freefield, "_get", return_value={"configured": True}) as get:
            result = freefield.status()
        get.assert_called_once_with("/api/gpu", freefield.MAX_STATUS_BYTES)
        self.assertFalse(result["execution_enabled"])

    def test_rejects_oversized_response(self):
        with patch.dict(os.environ, {"JARVIS_FREEFIELD_BASE_URL": "https://example.modal.run", "JARVIS_FREEFIELD_TOKEN": "secret"}, clear=True), \
             patch.object(freefield.urllib.request, "build_opener") as build:
            response = build.return_value.open.return_value.__enter__.return_value
            response.status = 200
            response.read.return_value = b"x" * (freefield.MAX_STATUS_BYTES + 1)
            with self.assertRaisesRegex(RuntimeError, "freefield_response_too_large"):
                freefield._get("/api/gpu", freefield.MAX_STATUS_BYTES)


if __name__ == "__main__":
    unittest.main()
