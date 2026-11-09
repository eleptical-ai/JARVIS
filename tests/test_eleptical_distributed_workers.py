import tempfile, unittest
from pathlib import Path
from eleptical_distributed_workers import WorkerRegistryError, validate_worker, save_registry, load_registry, eligible_workers, create_job, status_summary

def sample(**kw):
    x={"protocol_version":1,"worker_id":"volunteer-pc-01","consent":True,"terms_accepted":True,"accelerator":"cpu","memory_gb":8,"vram_gb":0,"capabilities":["evaluation","dataset_audit"],"max_job_minutes":60,"enabled":True}
    x.update(kw); return x

class DistributedWorkerTests(unittest.TestCase):
    def test_consent_required(self):
        for kw in ({"consent":False},{"terms_accepted":False}):
            with self.assertRaises(WorkerRegistryError): validate_worker(sample(**kw))
    def test_allowlist_enforced(self):
        for kw in ({"capabilities":["shell"]},{"accelerator":"root"}):
            with self.assertRaises(WorkerRegistryError): validate_worker(sample(**kw))
    def test_registry_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"workers.json"; save_registry([sample()],p)
            self.assertEqual(load_registry(p)[0]["worker_id"],"volunteer-pc-01")
    def test_filtering(self):
        ws=[sample(),sample(worker_id="volunteer-gpu-02",accelerator="cuda",memory_gb=32,capabilities=["gpu_finetune"])]
        self.assertEqual(len(eligible_workers(ws,"evaluation")),1)
        self.assertEqual(len(eligible_workers(ws,"gpu_finetune",accelerator="cuda")),1)
        self.assertEqual(eligible_workers(ws,"evaluation",min_memory_gb=16),[])
    def test_job_descriptor_and_path_traversal(self):
        j=create_job("evaluation",dataset_manifest="data/reviewed.jsonl",base_model="Qwen/Qwen2.5-1.5B-Instruct")
        self.assertEqual(j["execution"],"manual_opt_in_worker_only")
        for p in ("../secret.jsonl","/tmp/a.jsonl","a.txt","data/../secret.jsonl"):
            with self.assertRaises(WorkerRegistryError): create_job("evaluation",dataset_manifest=p,base_model="Qwen/model")

    def test_cross_platform_absolute_and_traversal_paths_rejected(self):
        paths = (
            "C:/secret.jsonl",
            "C:secret.jsonl",
            r"C:\secret.jsonl",
            r"..\secret.jsonl",
            r"data\..\secret.jsonl",
            r"\\server\share\secret.jsonl",
        )
        for path in paths:
            with self.subTest(path=path):
                with self.assertRaises(WorkerRegistryError):
                    create_job("evaluation",dataset_manifest=path,base_model="Qwen/model")
    def test_model_and_task_validation(self):
        with self.assertRaises(WorkerRegistryError): create_job("shell",dataset_manifest="data/a.jsonl",base_model="Qwen/model")
        with self.assertRaises(WorkerRegistryError): create_job("evaluation",dataset_manifest="data/a.jsonl",base_model="--bad")
    def test_status_reports_safe_defaults(self):
        s=status_summary([sample()]); self.assertFalse(s["remote_execution_enabled"]); self.assertFalse(s["network_scanning_enabled"])

if __name__=="__main__": unittest.main()
