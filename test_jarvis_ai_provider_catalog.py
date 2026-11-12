"""Tests for the free AI provider discovery catalogue."""
import unittest

import jarvis_ai_provider_catalog as catalog


class ProviderCatalogTests(unittest.TestCase):
    def test_runtime_supported_entries_are_limited_to_implemented_adapters(self):
        names = {item["name"] for item in catalog.list_providers(status="runtime_supported")}
        self.assertEqual(names, {
            "Google AI Studio", "GroqCloud", "OpenRouter", "Mistral La Plateforme",
            "Cloudflare Workers AI", "Cohere", "Ollama",
        })

    def test_catalog_includes_multiple_ai_capability_categories(self):
        categories = {item["category"] for item in catalog.list_providers()}
        self.assertTrue({"llm", "image", "video", "speech_to_text", "text_to_speech",
                         "embeddings", "vision", "ocr", "search", "translation",
                         "safety", "music"}.issubset(categories))

    def test_directory_only_provider_is_not_misrepresented_as_integrated(self):
        item = catalog.get_provider("Replicate")
        self.assertEqual(item["status"], "catalog_only")
        self.assertIsNone(item["runtime"])

    def test_unknown_provider_returns_none(self):
        self.assertIsNone(catalog.get_provider("Unlimited fake API"))

    def test_results_are_defensive_copies(self):
        item = catalog.get_provider("GroqCloud")
        item["status"] = "unsafe"
        self.assertEqual(catalog.get_provider("GroqCloud")["status"], "runtime_supported")


if __name__ == "__main__":
    unittest.main()
