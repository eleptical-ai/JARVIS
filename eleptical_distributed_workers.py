"""Consent-based registry for volunteer Eleptical compute workers.

No network scanning, remote installation, or remote execution is performed.
The coordinator only validates opt-in manifests and exports job descriptors.
"""
from __future__ import annotations
import json, os, re, tempfile, time, uuid
from pathlib import Path, PureWindowsPath

TASKS={"dataset_audit","evaluation","cpu_finetune","gpu_finetune"}
ACCELERATORS={"cpu","cuda","rocm","mps"}
class WorkerRegistryError(ValueError): pass

def _integer(value,name,low,high):
    if isinstance(value,bool) or not isinstance(value,int) or not low<=value<=high:
        raise WorkerRegistryError(f"{name} must be an integer from {low} to {high}")
    return value

def validate_worker(item):
    if not isinstance(item,dict) or item.get("protocol_version")!=1:
        raise WorkerRegistryError("invalid worker manifest/protocol")
    wid=item.get("worker_id")
    if not isinstance(wid,str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{2,63}",wid):
        raise WorkerRegistryError("invalid worker_id")
    if item.get("consent") is not True or item.get("terms_accepted") is not True:
        raise WorkerRegistryError("explicit volunteer consent and terms acceptance required")
    accel=item.get("accelerator","cpu")
    caps=item.get("capabilities",[])
    if accel not in ACCELERATORS or not isinstance(caps,list) or not caps or any(x not in TASKS for x in caps):
        raise WorkerRegistryError("invalid accelerator or task capabilities")
    return {"protocol_version":1,"worker_id":wid,"consent":True,"terms_accepted":True,
      "accelerator":accel,"memory_gb":_integer(item.get("memory_gb",1),"memory_gb",1,4096),
      "vram_gb":_integer(item.get("vram_gb",0),"vram_gb",0,2048),
      "capabilities":sorted(set(caps)),"max_job_minutes":_integer(item.get("max_job_minutes",30),"max_job_minutes",1,1440),
      "enabled":item.get("enabled",True) is True,"last_seen":int(time.time())}

def load_registry(path="data/eleptical_workers.json"):
    p=Path(path)
    if not p.exists(): return []
    try: data=json.loads(p.read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError) as exc: raise WorkerRegistryError("registry unreadable") from exc
    if not isinstance(data,list) or len(data)>500: raise WorkerRegistryError("registry must be a list of at most 500 workers")
    return [validate_worker(x) for x in data]

def save_registry(workers,path="data/eleptical_workers.json"):
    if not isinstance(workers,list) or len(workers)>500: raise WorkerRegistryError("registry limit exceeded")
    checked=[validate_worker(x) for x in workers]
    p=Path(path); p.parent.mkdir(parents=True,exist_ok=True)
    # Use a unique same-directory temporary file so concurrent or interrupted
    # writes cannot expose a partial registry or collide on a predictable name.
    fd, tmp_name = tempfile.mkstemp(prefix=f".{p.name}.", suffix=".tmp", dir=str(p.parent))
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(checked, stream, indent=2)
            stream.write("\\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, p)
    finally:
        try:
            tmp.unlink()
        except FileNotFoundError:
            pass

def eligible_workers(workers,task,*,min_memory_gb=1,accelerator=None):
    if task not in TASKS: raise WorkerRegistryError("unsupported task")
    _integer(min_memory_gb,"min_memory_gb",1,4096)
    if accelerator is not None and accelerator not in ACCELERATORS: raise WorkerRegistryError("unsupported accelerator")
    result=[]
    for raw in workers:
        w=validate_worker(raw)
        if w["enabled"] and task in w["capabilities"] and w["memory_gb"]>=min_memory_gb and (accelerator is None or w["accelerator"]==accelerator): result.append(w)
    return result

def create_job(task,*,dataset_manifest,base_model,max_minutes=30,min_memory_gb=1,accelerator=None):
    if task not in TASKS: raise WorkerRegistryError("unsupported task")
    if not isinstance(dataset_manifest,str) or len(dataset_manifest)>300: raise WorkerRegistryError("invalid dataset manifest")
    p=Path(dataset_manifest)
    windows_path=PureWindowsPath(dataset_manifest)
    # Job descriptors may be consumed on Windows or POSIX volunteer machines.
    # Accept only POSIX-style relative paths so Windows drive paths, UNC paths,
    # and backslash traversal cannot pass validation on a POSIX coordinator.
    if (p.is_absolute() or windows_path.is_absolute() or windows_path.drive
            or "\\" in dataset_manifest or ".." in p.parts
            or not dataset_manifest.endswith((".json",".jsonl"))):
        raise WorkerRegistryError("manifest must be a relative JSON/JSONL path without traversal")
    if not isinstance(base_model,str) or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",base_model): raise WorkerRegistryError("invalid model repository ID")
    if accelerator is not None and accelerator not in ACCELERATORS: raise WorkerRegistryError("invalid accelerator")
    return {"protocol_version":1,"job_id":str(uuid.uuid4()),"task":task,"dataset_manifest":dataset_manifest,
      "base_model":base_model,"max_minutes":_integer(max_minutes,"max_minutes",1,1440),
      "min_memory_gb":_integer(min_memory_gb,"min_memory_gb",1,4096),"accelerator":accelerator,
      "execution":"manual_opt_in_worker_only","requires_dataset_license_review":True,
      "requires_result_validation":True,"created_at":int(time.time())}

def status_summary(workers):
    checked=[validate_worker(x) for x in workers]
    return {"registered_workers":len(checked),"enabled_workers":sum(w["enabled"] for w in checked),
      "by_accelerator":{a:sum(w["enabled"] and w["accelerator"]==a for w in checked) for a in sorted(ACCELERATORS)},
      "remote_execution_enabled":False,"network_scanning_enabled":False}

if __name__=="__main__":
    print(json.dumps(status_summary(load_registry()),indent=2))
