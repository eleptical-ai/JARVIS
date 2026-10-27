import json, tempfile, unittest
from pathlib import Path
from eleptical_dataset_audit import audit_split

class DatasetAuditTests(unittest.TestCase):
    def test_deduplicates_and_splits_with_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); source=root/"input.jsonl"; out=root/"out"
            rows=[]
            for i in range(10):
                rows.append({"prompt":f"question {i}","response":f"answer {i}","provenance":f"internal-reviewed-set#{i}","license":"CC0-1.0"})
            rows.append(rows[0])
            source.write_text("".join(json.dumps(x)+"\n" for x in rows),encoding="utf-8")
            report=audit_split(source,out,min_examples=10)
            self.assertEqual(report["unique_examples"],10)
            self.assertEqual(report["duplicate_examples_removed"],1)
            self.assertTrue((out/"train.jsonl").exists())
            self.assertTrue((out/"eval.jsonl").exists())
            self.assertTrue((out/"audit-report.json").exists())
    def test_rejects_missing_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); source=root/"input.jsonl"
            source.write_text(json.dumps({"prompt":"q","response":"a"})+"\n",encoding="utf-8")
            with self.assertRaises(ValueError):
                audit_split(source,root/"out",min_examples=1)

if __name__=="__main__": unittest.main()
