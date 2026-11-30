"""Tests for companion snapshot validation."""

import importlib.util
import unittest
from pathlib import Path

path = (
    Path(__file__).resolve().parents[1]
    / "custom_components"
    / "infrastructure_ha_monitor"
    / "snapshot.py"
)

spec = importlib.util.spec_from_file_location(
    "companion_snapshot", path
)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

evaluate = module.evaluate_snapshot


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.snapshot = {
            "schema_version": 1,
            "node_id": "test_agent",
            "timestamp": 950,
        }

    def check(self, **changes):
        snapshot = {**self.snapshot, **changes}

        return evaluate(
            snapshot, "test_agent", 1000, 120
        )

    def test_fresh(self):
        self.assertEqual(
            self.check(),
            (True, "snapshot_fresh"),
        )

    def test_stale(self):
        self.assertEqual(
            self.check(timestamp=800),
            (False, "snapshot_stale"),
        )

    def test_wrong_node(self):
        self.assertEqual(
            self.check(node_id="other"),
            (False, "node_mismatch"),
        )

    def test_unsupported_schema(self):
        self.assertFalse(
            self.check(schema_version=2)[0]
        )

    def test_clock_skew(self):
        self.assertFalse(
            self.check(timestamp=1100)[0]
        )

    def test_invalid_timestamp(self):
        for value in (None, "950", True, float("nan")):
            with self.subTest(value=value):
                self.assertFalse(
                    self.check(timestamp=value)[0]
                )

    def test_unavailable(self):
        self.assertEqual(
            evaluate(
                self.snapshot,
                "test_agent",
                1000,
                120,
                available=False,
            ),
            (False, "snapshot_unavailable"),
        )

    def test_missing(self):
        self.assertFalse(
            evaluate({}, "test_agent", 1000, 120)[0]
        )


if __name__ == "__main__":
    unittest.main()
