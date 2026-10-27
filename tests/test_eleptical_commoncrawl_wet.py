import gzip, json, tempfile, unittest
from pathlib import Path
from eleptical_commoncrawl_wet import records, process

class CommonCrawlWetTests(unittest.TestCase):
    def test_parse_wet_and_filter(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); wet=root/"sample.wet.gz"; out=root/"out.jsonl"
            data=("WARC/1.0\nWARC-Type: conversion\nWARC-Target-URI: https://docs.example.org/page\nWARC-Identified-Content-Language: eng\n\n"
                  + ("A useful public documentation sentence. " * 30) + "\n")
            with gzip.open(wet,"wt",encoding="utf-8") as f: f.write(data)
            parsed=list(records(wet))
            self.assertEqual(parsed[0][0]["warc-target-uri"],"https://docs.example.org/page")
            result=process([wet],out,max_records=10,min_chars=100)
            self.assertEqual(result["pages_saved"],1)
            row=json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(row["license_status"],"unverified")
            self.assertEqual(row["purpose"],"retrieval_only_pending_rights_review")
    def test_host_allowlist(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); wet=root/"sample.wet"; out=root/"out.jsonl"
            wet.write_text("WARC/1.0\nWARC-Type: conversion\nWARC-Target-URI: https://a.example/page\n\n"+("Long content sentence. "*30),encoding="utf-8")
            result=process([wet],out,max_records=10,min_chars=100,allow_hosts=["b.example"])
            self.assertEqual(result["pages_saved"],0)

if __name__=="__main__": unittest.main()
