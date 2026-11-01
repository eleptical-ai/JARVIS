"""Tests for evidence-first JARVIS fact-checking."""
import unittest
from jarvis_fact_check import assess_evidence, fact_check_claim


class FactCheckTests(unittest.TestCase):
    def test_empty_results_never_become_false_verdict(self):
        result = assess_evidence("The moon is made of cheese", [])
        self.assertEqual(result["status"], "insufficient_evidence")
        self.assertEqual(result["verdict"], "unverified")

    def test_diverse_sources_are_evidence_not_a_verdict(self):
        result = assess_evidence("A public health report was published", [
            {"title": "Public health report", "url": "https://www.gov.example/report", "snippet": "report published"},
            {"title": "Independent coverage", "url": "https://news.example/item", "snippet": "public health report"},
        ])
        self.assertEqual(result["status"], "evidence_found_review_required")
        self.assertEqual(result["verdict"], "unverified")
        self.assertEqual(result["distinct_domains"], 2)

    def test_deduplicates_urls_and_rejects_invalid_urls(self):
        item = {"title": "Claim", "url": "https://example.com/a", "snippet": "some evidence"}
        result = assess_evidence("Claim is reported", [item, item, {"title": "bad", "url": "javascript:alert(1)"}])
        self.assertEqual(result["evidence_count"], 1)

    def test_claim_validation_and_limit(self):
        with self.assertRaises(ValueError):
            fact_check_claim(" ")
        with self.assertRaises(ValueError):
            fact_check_claim("claim", limit=0)
        with self.assertRaises(ValueError):
            fact_check_claim("x" * 1201)

    def test_search_failure_is_reported_honestly(self):
        def fail(_):
            raise RuntimeError("sensitive details must not leak")
        result = fact_check_claim("A claim", search_fn=fail)
        self.assertEqual(result["status"], "search_unavailable")
        self.assertEqual(result["verdict"], "unverified")
        self.assertEqual(result["search_errors"], ["RuntimeError"])


if __name__ == "__main__":
    unittest.main()
