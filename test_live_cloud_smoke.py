"""Unit tests for the live-cloud smoke check; no network requests are made."""
import contextlib
import io
import unittest
from pathlib import Path
from unittest.mock import call, patch

from scripts import live_cloud_smoke as smoke


HEALTH = {
    "service": "JARVIS Cloud Gateway",
    "core": "online",
    "public_chat_enabled": True,
    "ai_configured": True,
    "model": "gemini-3.8-flash",
}


class LiveCloudSmokeTests(unittest.TestCase):
    @patch.object(smoke, "fetch")
    def test_health_only_is_default_and_never_calls_public_chat(self, fetch):
        fetch.return_value = (200, {
            **HEALTH,
            "public_chat_enabled": False,
            "ai_configured": False,
        })
        output = io.StringIO()
        with patch.dict(smoke.os.environ, {smoke.CHAT_CONFIRMATION_ENV: ""}):
            with contextlib.redirect_stdout(output):
                self.assertEqual(smoke.main(), 0)
        self.assertEqual(fetch.call_args_list, [call("/api/health")])
        self.assertIn("SKIP AI chat", output.getvalue())
        self.assertIn("live AI inference was not tested", output.getvalue())
        self.assertIn("GitHub Actions runs remain health-only", output.getvalue())
        self.assertIn("in the process environment", output.getvalue())
        self.assertNotIn("repository variable", output.getvalue())

    @patch.object(smoke, "fetch")
    def test_health_and_real_chat_are_both_required_after_no_charge_confirmation(self, fetch):
        fetch.side_effect = [
            (200, HEALTH),
            (200, {"status": "completed", "answer": "Live chat check succeeded."}),
        ]
        output = io.StringIO()
        with patch.dict(smoke.os.environ, {smoke.CHAT_CONFIRMATION_ENV: "true"}):
            with contextlib.redirect_stdout(output):
                self.assertEqual(smoke.main(), 0)
        self.assertEqual(fetch.call_args_list, [
            call("/api/health"),
            call("/api/public-chat", {
                "message": "In one short sentence, confirm that the JARVIS live chat check is working."
            }, timeout=120),
        ])
        self.assertIn("PASS health", output.getvalue())
        self.assertIn("PASS AI chat", output.getvalue())
        self.assertNotIn("Live chat check succeeded.", output.getvalue())

    @patch.object(smoke, "fetch")
    def test_fails_if_ai_is_not_configured_after_opt_in(self, fetch):
        fetch.return_value = (200, {**HEALTH, "ai_configured": False})
        output = io.StringIO()
        with patch.dict(smoke.os.environ, {smoke.CHAT_CONFIRMATION_ENV: "true"}):
            with contextlib.redirect_stderr(output):
                self.assertEqual(smoke.main(), 1)
        self.assertIn("AI_API_KEY is not configured", output.getvalue())
        fetch.assert_called_once_with("/api/health")

    @patch.object(smoke, "fetch")
    def test_fails_if_chat_is_degraded_after_opt_in(self, fetch):
        fetch.side_effect = [
            (200, HEALTH),
            (200, {"status": "degraded", "answer": "fallback"}),
        ]
        output = io.StringIO()
        with patch.dict(smoke.os.environ, {smoke.CHAT_CONFIRMATION_ENV: "true"}):
            with contextlib.redirect_stderr(output):
                self.assertEqual(smoke.main(), 1)
        self.assertIn("public AI chat returned no usable answer", output.getvalue())

    @patch.object(smoke.time, "sleep")
    @patch.object(smoke, "fetch")
    def test_retries_transient_provider_error_after_opt_in(self, fetch, sleep):
        fetch.side_effect = [
            (200, HEALTH),
            RuntimeError("/api/public-chat: HTTP 502 (AI_PROVIDER_HTTP_503)"),
            (200, {"status": "completed", "answer": "Recovered after retry."}),
        ]
        output = io.StringIO()
        with patch.dict(smoke.os.environ, {smoke.CHAT_CONFIRMATION_ENV: "true"}):
            with contextlib.redirect_stdout(output):
                self.assertEqual(smoke.main(), 0)
        sleep.assert_called_once_with(3)
        self.assertIn("retrying chat", output.getvalue())
        self.assertIn("PASS AI chat", output.getvalue())

    @patch.object(smoke.time, "sleep")
    @patch.object(smoke, "fetch")
    def test_does_not_retry_non_transient_error_after_opt_in(self, fetch, sleep):
        fetch.side_effect = [
            (200, HEALTH),
            RuntimeError("/api/public-chat: HTTP 400 (INVALID_REQUEST)"),
        ]
        with patch.dict(smoke.os.environ, {smoke.CHAT_CONFIRMATION_ENV: "true"}):
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(smoke.main(), 1)
        sleep.assert_not_called()
        self.assertEqual(fetch.call_count, 2)

    def test_github_workflow_does_not_inject_live_chat_confirmation(self):
        workflow_path = Path(__file__).parent / ".github" / "workflows" / "live-cloud-smoke.yml"
        workflow = workflow_path.read_text(encoding="utf-8")
        self.assertNotIn("vars.JARVIS_LIVE_CHAT_NO_CHARGE_CONFIRMED", workflow)
        self.assertNotIn("secrets.JARVIS_LIVE_CHAT_NO_CHARGE_CONFIRMED", workflow)
        self.assertNotIn("JARVIS_LIVE_CHAT_NO_CHARGE_CONFIRMED:", workflow)
        self.assertIn("python scripts/live_cloud_smoke.py", workflow)
        self.assertIn("Verify live health only; no AI inference", workflow)

    def test_workflow_pins_node24_actions_and_does_not_persist_checkout_token(self):
        workflow_path = Path(__file__).parent / ".github" / "workflows" / "live-cloud-smoke.yml"
        workflow = workflow_path.read_text(encoding="utf-8")
        self.assertIn("actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1", workflow)
        self.assertIn("actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0", workflow)
        self.assertIn("persist-credentials: false", workflow)


if __name__ == "__main__":
    unittest.main()
