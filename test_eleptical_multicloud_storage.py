"""Tests for provider-neutral multi-cloud failover."""
import hashlib
import unittest
from eleptical_multicloud_storage import MultiCloudStorage, NoHealthyReplicaError

class FakeProvider:
    def __init__(self, provider_id, online=True, corrupt=False):
        self.provider_id, self.online, self.corrupt = provider_id, online, corrupt
        self.objects = {}
    def health(self):
        return self.online
    def put(self, key, data):
        if not self.online:
            raise ConnectionError("offline")
        self.objects[key] = data
    def get(self, key):
        if not self.online or key not in self.objects:
            raise ConnectionError("unavailable")
        data = self.objects[key]
        return data + b"corrupt" if self.corrupt else data

class MultiCloudTests(unittest.TestCase):
    def test_write_replicates_to_available_providers(self):
        a, b, c = FakeProvider("a"), FakeProvider("b", False), FakeProvider("c")
        result = MultiCloudStorage([a, b, c], min_write_copies=2).put("weights/chunk-1", b"payload")
        self.assertTrue(result.durable)
        self.assertEqual(result.written, ("a", "c"))
        self.assertEqual(result.failed, ("b",))
    def test_read_fails_over_when_first_provider_is_down(self):
        a, b = FakeProvider("a", False), FakeProvider("b")
        b.objects["knowledge/doc-1"] = b"hello"
        digest = hashlib.sha256(b"hello").hexdigest()
        self.assertEqual(MultiCloudStorage([a, b]).get("knowledge/doc-1", digest), b"hello")
    def test_corrupt_replica_is_skipped(self):
        a, b = FakeProvider("a", corrupt=True), FakeProvider("b")
        a.objects["x"] = b"hello"; b.objects["x"] = b"hello"
        digest = hashlib.sha256(b"hello").hexdigest()
        self.assertEqual(MultiCloudStorage([a, b]).get("x", digest), b"hello")
    def test_never_returns_unverified_data(self):
        a = FakeProvider("a"); a.objects["x"] = b"tampered"
        with self.assertRaises(NoHealthyReplicaError):
            MultiCloudStorage([a]).get("x", hashlib.sha256(b"original").hexdigest())
    def test_reports_insufficient_durability(self):
        result = MultiCloudStorage([FakeProvider("a"), FakeProvider("b", False)], min_write_copies=2).put("x", b"data")
        self.assertFalse(result.durable)
    def test_rejects_unsafe_keys_and_duplicate_providers(self):
        a = FakeProvider("a")
        with self.assertRaises(ValueError): MultiCloudStorage([a, FakeProvider("a")])
        with self.assertRaises(ValueError): MultiCloudStorage([a]).put("../secret", b"x")

if __name__ == "__main__":
    unittest.main()
