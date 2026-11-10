import unittest

from eleptical_satellite_grid import (
    AccessLevel,
    SatelliteCatalog,
    SatelliteCategory,
    SatelliteCommandGateway,
    SatelliteRecord,
)


class FakeAdapter:
    provider_id = "test-catalog"

    def __init__(self, records):
        self.records = records

    def fetch_catalog(self):
        return tuple(self.records)


class SatelliteCatalogTests(unittest.TestCase):
    def setUp(self):
        self.catalog = SatelliteCatalog()
        self.records = [
            SatelliteRecord("001", "Weather One", "Example Agency",
                            SatelliteCategory.WEATHER, "LEO", "fixture",
                            AccessLevel.PUBLIC),
            SatelliteRecord("002", "Nav Two", "Navigation Org",
                            SatelliteCategory.NAVIGATION, "MEO", "fixture",
                            AccessLevel.PUBLIC),
            SatelliteRecord("003", "Restricted Payload", "Defence Org",
                            SatelliteCategory.DEFENCE_RESTRICTED, "LEO",
                            "fixture", AccessLevel.RESTRICTED),
        ]
        self.catalog.register(FakeAdapter(self.records))

    def test_sync_and_search_all_categories(self):
        self.assertEqual(self.catalog.sync("test-catalog"), 3)
        self.assertEqual(len(self.catalog.search()), 3)

    def test_filter_by_category(self):
        self.catalog.sync("test-catalog")
        found = self.catalog.search(category=SatelliteCategory.WEATHER)
        self.assertEqual([r.catalog_id for r in found], ["001"])

    def test_filter_by_operator_case_insensitive(self):
        self.catalog.sync("test-catalog")
        found = self.catalog.search(operator="navigation")
        self.assertEqual([r.catalog_id for r in found], ["002"])

    def test_public_only_excludes_restricted_metadata(self):
        self.catalog.sync("test-catalog")
        found = self.catalog.search(public_only=True)
        self.assertEqual({r.catalog_id for r in found}, {"001", "002"})

    def test_duplicate_provider_rejected(self):
        with self.assertRaises(ValueError):
            self.catalog.register(FakeAdapter([]))

    def test_unknown_provider_rejected(self):
        with self.assertRaises(KeyError):
            self.catalog.sync("not-registered")

    def test_invalid_record_rejected(self):
        bad = FakeAdapter([{"catalog_id": "not-a-record"}])
        catalog = SatelliteCatalog()
        catalog.register(bad)
        with self.assertRaises(TypeError):
            catalog.sync("test-catalog")

    def test_satellite_commands_are_closed(self):
        with self.assertRaises(PermissionError):
            SatelliteCommandGateway().send_command("001", "reorient")


if __name__ == "__main__":
    unittest.main()
