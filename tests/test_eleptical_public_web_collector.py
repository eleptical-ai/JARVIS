import unittest
from eleptical_public_web_collector import canonical, TextExtractor

class PublicWebCollectorTests(unittest.TestCase):
    def test_canonical_rejects_non_http_and_credentials(self):
        self.assertIsNone(canonical("file:///etc/passwd"))
        self.assertIsNone(canonical("https://user:pass@example.com/"))
    def test_canonical_removes_fragment_and_skips_binary(self):
        self.assertEqual(canonical("https://example.com/page#section"),"https://example.com/page")
        self.assertIsNone(canonical("https://example.com/file.pdf"))
    def test_extracts_text_and_links(self):
        parser=TextExtractor()
        parser.feed('<html><title>Demo</title><p>Useful public documentation text.</p><a href="/next">Next</a><script>secret()</script></html>')
        self.assertIn("Useful public documentation text.", "".join(parser.parts))
        self.assertNotIn("secret()", "".join(parser.parts))
        self.assertEqual(parser.links, ["/next"])

if __name__=="__main__": unittest.main()
