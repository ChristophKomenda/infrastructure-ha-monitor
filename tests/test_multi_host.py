"""Multi-host correlation foundation tests."""

import copy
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

from correlation import correlate
from multi_host import (
    MAX_NODES,
    correlate_many,
    validate_nodes,
)


class MultiHostTests(unittest.TestCase):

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

        self.availability = {
            node: "online" for node in self.nodes
        }

    def report(self, now=1005):
        return correlate_many(
            self.snapshots,
            self.availability,
            self.nodes,
            now=now,
        )

    def fail_gateway(self, node):
        self.snapshots[node]["data"]["network"][
            "gateway"
        ] = False

    def test_healthy(self):
        self.assertEqual(self.report()["status"], "healthy")

    def test_coverage(self):
        self.assertEqual(
            self.report()["coverage_percent"], 100
        )

    def test_configured_hosts(self):
        self.assertEqual(
            self.report()["configured_hosts"], 3
        )

    def test_fresh_hosts(self):
        self.assertEqual(
            self.report()["fresh_hosts"], 3
        )

    def test_single_host_failure(self):
        self.fail_gateway("host-a")
        report = self.report()

        self.assertEqual(report["status"], "degraded")
        self.assertEqual(
            report["affected_hosts"], ["host-a"]
        )

    def test_shared_symptoms(self):
        self.fail_gateway("host-a")
        self.fail_gateway("host-b")

        report = self.report()

        self.assertEqual(
            report["diagnosis"], "shared_observed_symptoms"
        )

        self.assertEqual(
            report["symptom_groups"][0]["affected_count"], 2
        )

    def test_no_root_cause_claim(self):
        self.fail_gateway("host-a")
        self.fail_gateway("host-b")

        report = self.report()

        self.assertIs(report["root_cause_confirmed"], False)

        self.assertIs(
            report["symptom_groups"][0]["root_cause_confirmed"],
            False,
        )

    def test_critical_host(self):
        self.snapshots["host-c"]["status"] = "critical"

        self.assertEqual(
            self.report()["status"], "critical"
        )

    def test_missing_host(self):
        del self.snapshots["host-c"]
        report = self.report()

        self.assertEqual(report["status"], "unknown")
        self.assertEqual(report["known_hosts"], 2)
        self.assertEqual(report["coverage_percent"], 66.67)

    def test_offline_host(self):
        self.availability["host-c"] = "offline"

        self.assertEqual(
            self.report()["status"], "unknown"
        )

    def test_stale_host(self):
        self.snapshots["host-c"]["timestamp"] = 900

        self.assertEqual(
            self.report()["fresh_hosts"], 2
        )

    def test_future_host(self):
        self.snapshots["host-c"]["timestamp"] = 1100

        self.assertEqual(
            self.report()["fresh_hosts"], 2
        )

    def test_timestamp_overflow(self):
        self.snapshots["host-c"]["timestamp"] = 10 ** 400

        self.assertEqual(
            self.report()["status"], "unknown"
        )

    def test_unaligned_snapshots(self):
        self.snapshots["host-c"]["timestamp"] = 980

        report = self.report()

        self.assertFalse(report["snapshots_aligned"])
        self.assertEqual(report["status"], "unknown")

    def test_unaligned_no_grouping(self):
        self.fail_gateway("host-a")
        self.fail_gateway("host-b")

        self.snapshots["host-b"]["timestamp"] = 980

        self.assertEqual(
            self.report()["symptom_groups"], []
        )

    def test_invalid_network(self):
        self.snapshots["host-a"]["data"]["network"] = []

        self.assertEqual(
            self.report()["status"], "unknown"
        )

    def test_invalid_boolean(self):
        self.snapshots["host-a"]["data"]["network"][
            "gateway"
        ] = 1

        self.assertEqual(
            self.report()["status"], "unknown"
        )

    def test_invalid_edges(self):
        self.snapshots["host-a"]["data"]["cloudflare_edge"][
            "reachable"
        ] = 5

        self.assertEqual(
            self.report()["status"], "unknown"
        )

    def test_unknown_status(self):
        self.snapshots["host-a"]["status"] = "pending"

        self.assertEqual(
            self.report()["status"], "unknown"
        )

    def test_duplicate_nodes(self):
        self.assertFalse(validate_nodes(("a", "a")))

    def test_invalid_node_name(self):
        self.assertFalse(validate_nodes(("a", "bad/node")))

    def test_invalid_node_type(self):
        self.assertFalse(validate_nodes(("a", [])))

    def test_too_few_nodes(self):
        self.assertFalse(validate_nodes(("a",)))

    def test_too_many_nodes(self):
        self.assertFalse(validate_nodes([
            str(i) for i in range(MAX_NODES + 1)
        ]))

    def test_maximum_nodes(self):
        self.assertTrue(validate_nodes([
            str(i) for i in range(MAX_NODES)
        ]))

    def test_two_host_compatibility(self):
        nodes = self.nodes[:2]

        for failed in (False, True):
            with self.subTest(failed=failed):
                if failed:
                    self.fail_gateway("host-a")

                old = correlate(
                    self.snapshots,
                    self.availability,
                    now=1005,
                    nodes=nodes,
                )

                new = correlate_many(
                    self.snapshots,
                    self.availability,
                    nodes,
                    now=1005,
                )

                self.assertEqual(
                    new["status"], old["status"]
                )

                self.assertEqual(
                    new["diagnosis"], old["diagnosis"]
                )

    def test_strict_json(self):
        json.dumps(self.report(), allow_nan=False)

    def test_deterministic(self):
        self.assertEqual(self.report(), self.report())

    def test_input_not_modified(self):
        before = copy.deepcopy(self.snapshots)

        self.report()

        self.assertEqual(self.snapshots, before)

    def test_invalid_now(self):
        report = self.report(now=float("nan"))

        self.assertEqual(
            report["diagnosis"], "invalid_configuration"
        )

    def test_unconfigured_hosts_ignored(self):
        self.snapshots["other"] = {
            "status": "critical"
        }

        self.assertEqual(
            self.report()["configured_hosts"], 3
        )

        self.assertEqual(
            self.report()["status"], "healthy"
        )


if __name__ == "__main__":
    unittest.main()
