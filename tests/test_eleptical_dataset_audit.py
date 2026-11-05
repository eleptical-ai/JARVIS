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
            duplicate = dict(rows[0])
            duplicate["provenance"] = "additional-reviewed-source"
            rows.append(duplicate)
            source.write_text("".join(json.dumps(x)+"\n" for x in rows),encoding="utf-8")
            report=audit_split(source,out,min_examples=10)
            self.assertEqual(report["unique_examples"],10)
            self.assertEqual(report["duplicate_examples_removed"],1)
            self.assertEqual(report["reviewed_source_rows"],11)
            provenance_pairs = {(item["provenance"], item["license"]) for item in report["provenance_license_records"]}
            self.assertIn((rows[0]["provenance"], rows[0]["license"]), provenance_pairs)
            self.assertIn(("additional-reviewed-source", rows[0]["license"]), provenance_pairs)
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
            source.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
            report = audit_split(source, out, min_examples=10, seed=7)
            train = [json.loads(line)["messages"][0]["content"] for line in (out / "train.jsonl").read_text(encoding="utf-8").splitlines()]
            evaluation = [json.loads(line)["messages"][0]["content"] for line in (out / "eval.jsonl").read_text(encoding="utf-8").splitlines()]
            normalize = lambda value: " ".join(value.casefold().split())
            self.assertFalse({normalize(p) for p in train} & {normalize(p) for p in evaluation})
            self.assertEqual(report["unique_prompt_groups"], 10)

    def test_rejects_duplicate_content_with_conflicting_license(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); source = root / "input.jsonl"; out = root / "out"
            rows = [
                {"prompt": f"question {i}", "response": f"answer {i}",
                 "provenance": f"reviewed#{i}", "license": "CC0-1.0"}
                for i in range(10)
            ]
            conflicting = dict(rows[0])
            conflicting["license"] = "License-Conflict"
            rows.append(conflicting)
            source.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "duplicate_prompt_response_has_conflicting_license"):
                audit_split(source, out, min_examples=10)
            self.assertFalse(out.exists())

    def test_rejects_missing_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); source=root/"input.jsonl"
            source.write_text(json.dumps({"prompt":"q","response":"a"})+"\n",encoding="utf-8")
            with self.assertRaises(ValueError):
                audit_split(source,root/"out",min_examples=1)


    def test_rejects_oversized_source_before_parsing(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); source = root / "input.jsonl"
            source.write_text("{}\n", encoding="utf-8")
            with patch("eleptical_dataset_audit.MAX_SOURCE_BYTES", 1):
                with self.assertRaisesRegex(ValueError, "byte limit"):
                    audit_split(source, root / "out", min_examples=1)

    def test_rejects_overlong_line_with_bounded_read(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); source = root / "input.jsonl"
            source.write_bytes(b'{"prompt":"' + b"x" * 100 + b'"}\n')
            with patch("eleptical_dataset_audit.MAX_LINE_BYTES", 64):
                with self.assertRaisesRegex(ValueError, "line_too_long"):
                    audit_split(source, root / "out", min_examples=1)

    def test_rejects_more_than_configured_unique_examples(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); source = root / "input.jsonl"
            rows = [
                {"prompt": f"question {i}", "response": f"answer {i}",
                 "provenance": "reviewed", "license": "CC0-1.0"}
                for i in range(11)
            ]
            source.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
            with patch("eleptical_dataset_audit.MAX_EXAMPLES", 10):
                with self.assertRaisesRegex(ValueError, "10-unique-example limit"):
                    audit_split(source, root / "out", min_examples=1)

    def test_caps_invalid_row_diagnostics(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); source = root / "input.jsonl"
            source.write_text("{bad}\n{bad}\n{bad}\n{bad}\n{bad}\n", encoding="utf-8")
            with patch("eleptical_dataset_audit.MAX_ERRORS_REPORTED", 2):
                with self.assertRaises(ValueError) as caught:
                    audit_split(source, root / "out", min_examples=1)
            message = str(caught.exception)
            self.assertIn("found 5 invalid rows", message)
            self.assertIn("maximum 2 shown", message)
            self.assertNotIn("'line': 3", message)

    def test_refuses_to_overwrite_source_dataset(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); source = root / "train.jsonl"
            rows = [
                {"prompt": f"question {i}", "response": f"answer {i}",
                 "provenance": "reviewed", "license": "CC0-1.0"}
                for i in range(10)
            ]
            source.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "must not overwrite"):
                audit_split(source, root, min_examples=10)
            self.assertEqual(len(source.read_text(encoding="utf-8").splitlines()), 10)

    def test_bounds_provenance_report_size(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); source = root / "input.jsonl"; out = root / "out"
            rows = [
                {"prompt": f"question {i}", "response": f"answer {i}",
                 "provenance": f"reviewed#{i}", "license": "CC0-1.0"}
                for i in range(10)
            ]
            source.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
            with patch("eleptical_dataset_audit.MAX_PROVENANCE_LICENSE_RECORDS", 2):
                report = audit_split(source, out, min_examples=10)
            self.assertEqual(len(report["provenance_license_records"]), 2)
            self.assertTrue(report["provenance_license_records_truncated"])
            self.assertEqual(report["provenance_license_examples"], 10)

    def test_rejects_invalid_utf8(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); source = root / "input.jsonl"
            source.write_bytes(b"\xff\xfe\n")
            with self.assertRaisesRegex(ValueError, "invalid_utf8"):
                audit_split(source, root / "out", min_examples=1)

    def test_rejects_boolean_minimum_example_count(self):
        with self.assertRaisesRegex(ValueError, "min_examples must be"):
            audit_split(Path("unused.jsonl"), Path("out"), min_examples=True)

if __name__=="__main__": unittest.main()
