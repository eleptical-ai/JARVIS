import gzip, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from eleptical_commoncrawl_download import run

class CommonCrawlDownloadTests(unittest.TestCase):
    def test_invalid_crawl_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                run("../../bad", Path(tmp))
    def test_budget_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                run("CC-MAIN-2026-43", Path(tmp), max_files=11)

if __name__=="__main__": unittest.main()
