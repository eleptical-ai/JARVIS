import base64
import io
import json
import unittest
from unittest.mock import patch

import jarvis_image_analysis as image


class ImageValidationTests(unittest.TestCase):
    def test_accepts_jpeg_signature(self):
        raw = b"\xff\xd8\xffsample"
        encoded = base64.b64encode(raw).decode()
        self.assertEqual(image.validate_image("image/jpeg", encoded), raw)

    def test_rejects_mime_signature_mismatch(self):
        encoded = base64.b64encode(b"not a png").decode()
        with self.assertRaisesRegex(ValueError, "does not match"):
            image.validate_image("image/png", encoded)

    def test_rejects_invalid_base64(self):
        with self.assertRaisesRegex(ValueError, "invalid_base64"):
            image.validate_image("image/jpeg", "%%%")

    def test_rejects_unsupported_svg(self):
        with self.assertRaisesRegex(ValueError, "supported image types"):
            image.validate_image("image/svg+xml", base64.b64encode(b"<svg/>").decode())

    def test_rejects_oversized_image(self):
        encoded = base64.b64encode(b"\xff\xd8\xff" + b"x" * image.MAX_IMAGE_BYTES).decode()
        with self.assertRaisesRegex(ValueError, "4 MiB"):
            image.validate_image("image/jpeg", encoded)


class ImageProviderTests(unittest.TestCase):
    def test_openai_compatible_sends_image_and_returns_analysis(self):
        raw = b"\xff\xd8\xfftest"
        encoded = base64.b64encode(raw).decode()
        response = io.BytesIO(json.dumps({
            "choices": [{"message": {"content": "A person wearing a blue jacket is standing beside a bicycle."}}]
        }).encode())
        with patch("jarvis_image_analysis.urlopen", return_value=response) as mocked:
            result = image.analyze_image(
                "image/jpeg", encoded, provider="openai_compatible",
                api_key="test-key", model="vision-test",
                base_url="https://provider.example/v1",
            )
        request = mocked.call_args.args[0]
        payload = json.loads(request.data.decode())
        self.assertEqual(request.full_url, "https://provider.example/v1/chat/completions")
        self.assertIn("data:image/jpeg;base64,", payload["messages"][1]["content"][1]["image_url"]["url"])
        self.assertIn("do not identify", payload["messages"][0]["content"])
        self.assertIn("blue jacket", result["analysis"])
        self.assertFalse(result["stored"])

    def test_anthropic_uses_base64_image_block(self):
        raw = b"\x89PNG\r\n\x1a\ntest"
        encoded = base64.b64encode(raw).decode()
        response = io.BytesIO(json.dumps({"content": [{"type": "text", "text": "A red mug."}]}).encode())
        with patch("jarvis_image_analysis.urlopen", return_value=response) as mocked:
            result = image.analyze_image(
                "image/png", encoded, provider="anthropic",
                api_key="test-key", model="claude-vision",
                anthropic_base_url="https://anthropic.example",
            )
        payload = json.loads(mocked.call_args.args[0].data.decode())
        self.assertEqual(payload["messages"][0]["content"][0]["source"]["media_type"], "image/png")
        self.assertEqual(result["analysis"], "A red mug.")

    def test_rejects_provider_without_image_support(self):
        encoded = base64.b64encode(b"\xff\xd8\xfftest").decode()
        with self.assertRaisesRegex(RuntimeError, "UNSUPPORTED_FOR_PROVIDER"):
            image.analyze_image("image/jpeg", encoded, provider="hybrid", api_key="test-key")

    def test_requires_provider_key(self):
        encoded = base64.b64encode(b"\xff\xd8\xfftest").decode()
        with self.assertRaisesRegex(RuntimeError, "NOT_CONFIGURED"):
            image.analyze_image("image/jpeg", encoded, provider="openai", api_key="")


if __name__ == "__main__":
    unittest.main()
