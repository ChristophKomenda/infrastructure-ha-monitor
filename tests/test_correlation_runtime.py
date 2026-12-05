"""Multi-host runtime compatibility tests."""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
        / "src"
        / "infrastructure_ha_monitor"
    ),
)

from confirmation import Confirmation
from correlation import correlate, NODES
from correlation_runtime import (
    runtime_config,
    history_path,
    evaluate,
    confirmation_timestamps,
    snapshot_skew,
)


class RuntimeTests(unittest.TestCase):

    def setUp(self):
        self.nodes = ("host-a", "host-b", "host-c")

        self.snapshots = {
            node: {
                "schema_version": 1,
                "node_id": node,
                "timestamp": 1000,
                "status": "healthy",
                "data": {
                    "network": {
                        "gateway": True,
                        "google": True,
                        "cloudflare": True,
                    },
                    "cloudflare_edge": {
                        "total": 4,
                        "reachable": 4,
                    },
                },
            }
            for node in self.nodes
        }

        self.available = {
            node: "online" for node in self.nodes
        }

    def test_default_legacy(self):
        self.assertEqual(
            runtime_config({}),
            ("legacy", NODES),
        )

    def test_explicit_legacy(self):
        self.assertEqual(
            runtime_config({
                "correlation_mode": "legacy",
                "correlation_nodes": ["a", "b"],
            }),
            ("legacy", ("a", "b")),
        )

    def test_multi_host(self):
        mode, nodes = runtime_config({
            "correlation_mode": "multi_host",
            "correlation_nodes": list(self.nodes),
        })

        self.assertEqual(mode, "multi_host")
        self.assertEqual(nodes, self.nodes)

    def test_invalid_mode(self):
        with self.assertRaises(ValueError):
            runtime_config({
                "correlation_mode": "invalid",
            })

    def test_legacy_rejects_three(self):
        with self.assertRaises(ValueError):
            runtime_config({
                "correlation_nodes": list(self.nodes),
            })

    def test_duplicate_nodes(self):
        with self.assertRaises(ValueError):
            runtime_config({
                "correlation_mode": "multi_host",
                "correlation_nodes": ["a", "a"],
            })

    def test_invalid_nodes(self):
        with self.assertRaises(ValueError):
            runtime_config({
                "correlation_mode": "multi_host",
                "correlation_nodes": ["a", "a/b"],
            })

    def test_reserved_node(self):
        with self.assertRaises(ValueError):
            runtime_config({
                "correlation_nodes": [
                    "a", "correlation",
                ],
            })

    def test_invalid_node_container(self):
        with self.assertRaises(ValueError):
            runtime_config({
                "correlation_nodes": "ab",
            })

    def test_legacy_history_path(self):
        self.assertEqual(
            history_path("/data", "legacy", ("a", "b")),
            Path("/data/infrastructure.sqlite3"),
        )

    def test_multi_history_path(self):
        path = history_path(
            "/data", "multi_host", self.nodes
        )

        self.assertNotEqual(
            path,
            Path("/data/infrastructure.sqlite3"),
        )

        self.assertTrue(
            path.name.startswith("infrastructure-multi-")
        )

    def test_history_deterministic(self):
        first = history_path(
            "/data", "multi_host", self.nodes
        )

        second = history_path(
            "/data", "multi_host", self.nodes
        )

        self.assertEqual(first, second)

    def test_history_group_isolation(self):
        first = history_path(
            "/data", "multi_host", self.nodes
        )

        second = history_path(
            "/data", "multi_host", ("a", "b", "c")
        )

        self.assertNotEqual(first, second)

    def test_legacy_output_unchanged(self):
        nodes = self.nodes[:2]

        expected = correlate(
            self.snapshots,
            self.available,
            nodes=nodes,
            now=1005,
        )

        actual = evaluate(
            "legacy",
            self.snapshots,
            self.available,
            nodes,
            1005,
        )

        self.assertEqual(actual, expected)

    def test_multi_host_healthy(self):
        result = evaluate(
            "multi_host",
            self.snapshots,
            self.available,
            self.nodes,
            1005,
        )

        self.assertEqual(result["status"], "healthy")
        self.assertEqual(
            result["multi_host"]["configured_hosts"], 3
        )

    def test_missing_host(self):
        del self.snapshots["host-c"]

        result = evaluate(
            "multi_host",
            self.snapshots,
            self.available,
            self.nodes,
            1005,
        )

        self.assertEqual(result["status"], "unknown")

    def test_multi_strict_json(self):
        result = evaluate(
            "multi_host",
            self.snapshots,
            self.available,
            self.nodes,
            1005,
        )

        json.dumps(result, allow_nan=False)

    def test_confirmation_three_hosts(self):
        result = {"status": "healthy"}

        timestamps = confirmation_timestamps(
            result,
            self.snapshots,
            self.nodes,
        )

        self.assertEqual(
            timestamps, (1000.0, 1000.0, 1000.0)
        )

    def test_confirmation_missing_host(self):
        del self.snapshots["host-c"]

        timestamps = confirmation_timestamps(
            {"status": "healthy"},
            self.snapshots,
            self.nodes,
        )

        self.assertEqual(timestamps, ())

    def test_unknown_has_no_confirmation(self):
        timestamps = confirmation_timestamps(
            {"status": "unknown"},
            self.snapshots,
            self.nodes,
        )

        self.assertEqual(timestamps, ())

    def test_confirmation_requires_all_new(self):
        tracker = Confirmation(confirmations=2)

        tracker.update(
            "healthy", "none", (1000, 1000, 1000)
        )

        result = tracker.update(
            "healthy", "none", (1010, 1010, 1000)
        )

        self.assertEqual(
            result, ("unknown", "confirmation_pending")
        )

        result = tracker.update(
            "healthy", "none", (1010, 1010, 1010)
        )

        self.assertEqual(result, ("healthy", "none"))

    def test_confirmation_length_mismatch(self):
        tracker = Confirmation(confirmations=2)

        tracker.update(
            "healthy", "none", (1000, 1000, 1000)
        )

        result = tracker.update(
            "healthy", "none", (1010, 1010)
        )

        self.assertEqual(
            result, ("unknown", "confirmation_pending")
        )

    def test_empty_confirmation_rejected(self):
        tracker = Confirmation(confirmations=2)

        result = tracker.update(
            "healthy", "none", ()
        )

        self.assertEqual(result[0], "unknown")

    def test_skew(self):
        self.assertEqual(
            snapshot_skew([1000, 1005, 1015]), 15
        )

    def test_skew_missing(self):
        self.assertIsNone(snapshot_skew([1000]))

    def test_skew_nonfinite(self):
        self.assertIsNone(
            snapshot_skew([1000, float("inf")])
        )


if __name__ == "__main__":
    unittest.main()
