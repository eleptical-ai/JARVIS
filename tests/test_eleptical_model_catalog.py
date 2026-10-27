import unittest

from eleptical_model_catalog import normalize_model


class ModelCatalogTests(unittest.TestCase):
    def test_normalizes_hub_model_metadata(self):
        model = normalize_model({
            "modelId": "example/tiny-model",
            "pipeline_tag": "text-generation",
            "library_name": "transformers",
            "tags": ["license:apache-2.0", "en", "text-generation"],
            "downloads": 123,
            "likes": 7,
            "lastModified": "2026-01-01T00:00:00Z",
        })
        self.assertIsNotNone(model)
        self.assertEqual(model["id"], "example/tiny-model")
        self.assertEqual(model["task"], "text-generation")
        self.assertEqual(model["license"], "apache-2.0")
        self.assertEqual(model["downloads"], 123)
        self.assertFalse(model["weights_downloaded"])

    def test_ignores_record_without_identifier(self):
        self.assertIsNone(normalize_model({"downloads": 5}))

    def test_handles_missing_optional_fields(self):
        model = normalize_model({"id": "example/other"}, task="summarization")
        self.assertEqual(model["task"], "summarization")
        self.assertIsNone(model["license"])
        self.assertEqual(model["tags"], [])


if __name__ == "__main__":
    unittest.main()
