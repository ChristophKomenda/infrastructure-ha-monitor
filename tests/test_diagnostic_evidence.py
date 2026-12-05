"""Regression tests for structured diagnostic evidence."""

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

from correlation import correlate, NODES
from diagnostic_evidence import (
    build_evidence,
    source_evidence,
)


class DiagnosticEvidenceTests(unittest.TestCase):

    def setUp(self):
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
            for node in NODES
        }

        self.available = {
            node: "online" for node in NODES
        }

    def report(self, result=None, now=1005):
        if result is None:
            result = correlate(
                self.snapshots,
                self.available,
                now=now,
            )

        return build_evidence(
            result,
            self.snapshots,
            self.available,
            NODES,
            now,
        )

    def test_schema_version(self):
        self.assertEqual(self.report()["schema_version"], 1)

    def test_source_name(self):
        self.assertEqual(
            self.report()["source"],
            "infrastructure-ha-monitor",
        )

    def test_healthy(self):
        report = self.report()
        self.assertEqual(report["status"], "healthy")
        self.assertEqual(report["diagnosis"], "none")

    def test_no_root_cause_claim(self):
        self.assertIs(
            self.report()["root_cause_confirmed"], False
        )

    def test_source_count(self):
        self.assertEqual(len(self.report()["sources"]), 2)

    def test_source_identity(self):
        sources = self.report()["sources"]

        self.assertEqual(
            tuple(source["node_id"] for source in sources),
            NODES,
        )

    def test_freshness(self):
        self.assertTrue(self.report()["all_sources_fresh"])

    def test_age(self):
        self.assertEqual(
            self.report()["sources"][0]["age_seconds"],
            5,
        )

    def test_alignment(self):
        self.assertTrue(self.report()["snapshots_aligned"])

    def test_missing_source(self):
        del self.snapshots[NODES[0]]

        report = self.report()

        self.assertFalse(report["all_sources_fresh"])
        self.assertEqual(
            report["sources"][0]["measurements"], {}
        )

    def test_offline_source(self):
        self.available[NODES[0]] = "offline"

        source = self.report()["sources"][0]

        self.assertFalse(source["fresh"])
        self.assertEqual(source["status"], "unknown")
        self.assertEqual(source["measurements"], {})

    def test_stale_source(self):
        self.snapshots[NODES[0]]["timestamp"] = 900

        source = self.report()["sources"][0]

        self.assertFalse(source["fresh"])
        self.assertEqual(source["measurements"], {})

    def test_future_source(self):
        self.snapshots[NODES[0]]["timestamp"] = 1100

        self.assertFalse(
            self.report()["sources"][0]["fresh"]
        )

    def test_timestamp_overflow(self):
        self.snapshots[NODES[0]]["timestamp"] = 10 ** 400

        source = self.report()["sources"][0]

        self.assertFalse(source["snapshot_valid"])
        self.assertIsNone(source["timestamp"])

    def test_unknown_boolean(self):
        snapshot = self.snapshots[NODES[0]]
        snapshot["data"]["network"]["gateway"] = "false"

        source = source_evidence(
            NODES[0], snapshot, "online", 1005
        )

        self.assertIsNone(
            source["measurements"]["gateway_reachable"]
        )

    def test_valid_edge_counts(self):
        measurements = self.report()["sources"][0][
            "measurements"
        ]

        self.assertEqual(
            measurements["cloudflare_tcp_total"], 4
        )
        self.assertEqual(
            measurements["cloudflare_tcp_reachable"], 4
        )

    def test_invalid_edge_counts(self):
        snapshot = self.snapshots[NODES[0]]

        snapshot["data"]["cloudflare_edge"]["reachable"] = 5

        source = source_evidence(
            NODES[0], snapshot, "online", 1005
        )

        self.assertIsNone(
            source["measurements"]["cloudflare_tcp_reachable"]
        )

    def test_snapshot_skew(self):
        self.snapshots[NODES[0]]["timestamp"] = 980

        report = self.report()

        self.assertTrue(report["all_sources_fresh"])
        self.assertFalse(report["snapshots_aligned"])

    def test_shared_wan_evidence(self):
        for snapshot in self.snapshots.values():
            network = snapshot["data"]["network"]
            network["google"] = False
            network["cloudflare"] = False

            snapshot["data"]["cloudflare_edge"][
                "reachable"
            ] = 0

        report = self.report()

        self.assertEqual(
            report["diagnosis"],
            "possible_shared_wan_issue",
        )

        self.assertFalse(
            report["sources"][0]["measurements"][
                "google_icmp_reachable"
            ]
        )

        self.assertTrue(report["recommendations"])

    def test_pending_confirmation(self):
        report = self.report({
            "status": "unknown",
            "diagnosis": "confirmation_pending",
            "raw_status": "critical",
            "raw_diagnosis": "possible_shared_wan_issue",
        })

        self.assertEqual(report["confirmation"], "pending")
        self.assertEqual(report["raw_status"], "critical")

    def test_transition(self):
        report = self.report({
            "status": "healthy",
            "diagnosis": "none",
            "raw_status": "critical",
            "raw_diagnosis": "possible_shared_wan_issue",
        })

        self.assertEqual(report["confirmation"], "transition")

    def test_unknown_confirmation(self):
        self.available[NODES[0]] = "offline"

        self.assertEqual(
            self.report()["confirmation"], "unknown"
        )

    def test_strict_json(self):
        json.dumps(self.report(), allow_nan=False)

    def test_input_not_modified(self):
        before = copy.deepcopy(self.snapshots)

        self.report()

        self.assertEqual(self.snapshots, before)

    def test_private_data_not_exported(self):
        self.snapshots[NODES[0]]["data"]["password"] = (
            "private-test-value"
        )

        payload = json.dumps(self.report())

        self.assertNotIn("private-test-value", payload)

    def test_deterministic_output(self):
        self.assertEqual(self.report(), self.report())

    def test_unknown_diagnosis_recommendation(self):
        report = self.report({
            "status": "unknown",
            "diagnosis": "unknown_test_diagnosis",
        })

        self.assertTrue(report["recommendations"])


if __name__ == "__main__":
    unittest.main()
