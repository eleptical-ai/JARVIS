import json, tempfile, unittest
from pathlib import Path
from eleptical_knowledge_search import chunks, index_jsonl, search

class KnowledgeSearchTests(unittest.TestCase):
    def test_chunks_overlap(self):
        result=list(chunks("word " * 400, size=300, overlap=30))
        self.assertGreater(len(result),1)
        self.assertTrue(all(result))

    def test_index_and_search(self):
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/"source.jsonl"; db=Path(d)/"index.sqlite"
            source.write_text(json.dumps({
                "repo":"owner/repo","path":"README.md","source_url":"https://github.com/owner/repo/blob/main/README.md",
                "license":"mit","content":"Eleptical can retrieve public documentation with source citations. SQLite full text search supports local retrieval."
            })+"\n",encoding="utf-8")
            self.assertEqual(index_jsonl(str(source),str(db)),1)
            hits=search(str(db),"public documentation",3)
            self.assertEqual(len(hits),1)
            self.assertEqual(hits[0]["repo"],"owner/repo")
            self.assertIn("github.com",hits[0]["source_url"])

if __name__=="__main__": unittest.main()
