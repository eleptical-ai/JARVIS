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

    def test_duplicate_prompts_never_cross_train_eval_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); source = root / "input.jsonl"; out = root / "out"
            rows = [
                {"prompt": f"question {i}", "response": f"answer {i}",
                 "provenance": f"reviewed#{i}", "license": "CC0-1.0"}
                for i in range(10)
            ]
            rows.append({"prompt": "  QUESTION   0 ", "response": "alternate reviewed answer",
                         "provenance": "reviewed#alternate", "license": "CC0-1.0"})
            source.write_text("".join(json.dumps(row) + "\\n" for row in rows), encoding="utf-8")
            report = audit_split(source, out, min_examples=10, seed=7)
            train = [json.loads(line)["messages"][0]["content"] for line in (out / "train.jsonl").read_text(encoding="utf-8").splitlines()]
            evaluation = [json.loads(line)["messages"][0]["content"] for line in (out / "eval.jsonl").read_text(encoding="utf-8").splitlines()]
            normalize = lambda value: " ".join(value.casefold().split())
            self.assertFalse({normalize(p) for p in train} & {normalize(p) for p in evaluation})
            self.assertEqual(report["unique_prompt_groups"], 10)

    def test_rejects_missing_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); source=root/"input.jsonl"
            source.write_text(json.dumps({"prompt":"q","response":"a"})+"\n",encoding="utf-8")
            with self.assertRaises(ValueError):
                audit_split(source,root/"out",min_examples=1)

if __name__=="__main__": unittest.main()
