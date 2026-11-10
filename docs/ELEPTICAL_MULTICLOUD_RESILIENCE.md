# Eleptical multi-cloud resilience

## Purpose
Provider-neutral storage coordination for replicating objects to multiple
independently authorized providers and failing over reads when one is unavailable.
This reduces single-provider dependence; it does not create free/unlimited capacity
or bypass provider access controls.

## Implemented scaffold
- Provider adapter contract in eleptical_multicloud_storage.py.
- Writes attempt all configured adapters and report successful/failed copies.
- A write is marked durable only when the configured minimum replica count succeeds.
- Reads skip unhealthy providers and return only data matching the expected SHA-256.
- Tests simulate outages, corrupt replicas, insufficient durability, and unsafe keys.

## Important limitations
- No live provider is connected. No OAuth tokens, API keys, accounts, buckets,
  uploads, or remote transfers are included.
- Concrete adapters require the account owner's explicit authorization and must
  obey quotas, pricing, retention, and acceptable-use terms.
- This is not distributed consensus. Concurrent writes, version conflicts,
  tombstones, leases, encryption/key management, erasure coding, geographic
  placement, repair scheduling, and disaster-recovery drills remain future work.
- Encrypt client-side and verify hashes before using data from untrusted peers.
- Replication multiplies storage consumption: two full replicas require roughly
  twice the raw object capacity, before metadata and overhead.

## Local tests
python -m unittest -v test_eleptical_multicloud_storage
python -m py_compile eleptical_multicloud_storage.py test_eleptical_multicloud_storage.py
