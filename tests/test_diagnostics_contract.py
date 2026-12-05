"""Versioned diagnostics contract regression tests."""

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

from diagnostics_contract import (
    TOPIC,
    build_report,
)


class DiagnosticsContractTests(unittest.TestCase):

    def setUp(self):
        self.evidence = {
            "schema_version": 1,
            "source": "infrastructure-ha-monitor",
            "status": "healthy",
            "diagnosis": "none",
            "confirmation": "confirmed_classification",
            "all_sources_fresh": True,
            "snapshots_aligned": True,
            "recommendations": ["Continue monitoring."],
            "sources": [
                {
                    "node_id": node,
                    "timestamp": 1000,
                    "fresh": True,
                    "online": True,
                    "snapshot_valid": True,
                    "status": "healthy",
                    "measurements": {
                        "gateway_reachable": True,
                        "cloudflare_tcp_total": 4,
                        "cloudflare_tcp_reachable": 4,
                    },
                }
                for node in ("host-a", "host-b")
            ],
        }

    def report(self, now=1005):
        return build_report(self.evidence, now)

    def test_schema_version(self):
        self.assertEqual(self.report()["schema_version"], 1)

    def test_provider(self):
        self.assertEqual(
            self.report()["provider"],
            "infrastructure-ha-monitor",
        )

    def test_source_identity(self):
        self.assertEqual(
            self.report()["source_id"], "correlation"
        )

    def test_domain(self):
        self.assertEqual(
            self.report()["domain"], "infrastructure"
        )

    def test_topic_version(self):
        self.assertTrue(TOPIC.endswith("/diagnostics/v1"))

    def test_healthy(self):
        self.assertEqual(self.report()["status"], "healthy")

    def test_degraded(self):
        self.evidence["status"] = "degraded"
        self.assertEqual(self.report()["status"], "degraded")

    def test_critical(self):
        self.evidence["status"] = "critical"
        self.assertEqual(self.report()["status"], "critical")

    def test_freshness(self):
        self.assertTrue(self.report()["fresh"])

    def test_generated_at(self):
        self.assertEqual(self.report()["generated_at"], 1005)

    def test_observed_at(self):
        self.evidence["sources"][0]["timestamp"] = 990
        self.assertEqual(self.report()["observed_at"], 990)

    def test_stale_report(self):
        report = self.report(now=1100)

        self.assertFalse(report["fresh"])
        self.assertEqual(report["status"], "unknown")

    def test_future_source(self):
        self.evidence["sources"][0]["timestamp"] = 1100
        self.assertFalse(self.report()["fresh"])

    def test_offline_source(self):
        self.evidence["sources"][0]["online"] = False
        self.assertFalse(self.report()["fresh"])

    def test_invalid_source(self):
        self.evidence["sources"][0]["snapshot_valid"] = False
        self.assertFalse(self.report()["fresh"])

    def test_missing_source(self):
        self.evidence["sources"].pop()
        self.assertFalse(self.report()["fresh"])

    def test_duplicate_source(self):
        self.evidence["sources"][1]["node_id"] = "host-a"
        self.assertFalse(self.report()["fresh"])

    def test_source_alignment(self):
        self.evidence["sources"][0]["timestamp"] = 980
        self.assertFalse(self.report()["fresh"])

    def test_pending(self):
        self.evidence["confirmation"] = "pending"
        self.assertEqual(self.report()["status"], "pending")

    def test_transition(self):
        self.evidence["confirmation"] = "transition"
        self.assertEqual(self.report()["status"], "pending")

    def test_unknown_confirmation(self):
        self.evidence["confirmation"] = "unknown"
        self.assertEqual(self.report()["status"], "unknown")

    def test_invalid_schema(self):
        self.evidence["schema_version"] = True
        self.assertFalse(self.report()["fresh"])

    def test_wrong_provider(self):
        self.evidence["source"] = "other"
        self.assertFalse(self.report()["fresh"])

    def test_root_cause_not_confirmed(self):
        self.evidence["root_cause_confirmed"] = True
        self.assertIs(
            self.report()["root_cause_confirmed"], False
        )

    def test_private_measurements_excluded(self):
        self.evidence["sources"][0]["measurements"][
            "password"
        ] = "private-test-value"

        self.assertNotIn(
            "private-test-value",
            json.dumps(self.report()),
        )

    def test_stale_measurements_excluded(self):
        self.evidence["sources"][0]["fresh"] = False

        self.assertEqual(
            self.report()["evidence"][0]["measurements"],
            {},
        )

    def test_invalid_measurement(self):
        self.evidence["sources"][0]["measurements"][
            "gateway_reachable"
        ] = "true"

        self.assertIsNone(
            self.report()["evidence"][0]["measurements"][
                "gateway_reachable"
            ]
        )

    def test_strict_json(self):
        json.dumps(self.report(), allow_nan=False)

    def test_input_not_modified(self):
        before = copy.deepcopy(self.evidence)

        self.report()

        self.assertEqual(before, self.evidence)

    def test_invalid_generated_at(self):
        with self.assertRaises(ValueError):
            self.report(now=float("nan"))

    def test_invalid_evidence(self):
        report = build_report(None, 1005)

        self.assertEqual(report["status"], "unknown")
        self.assertFalse(report["fresh"])

    def test_unknown_recommendation(self):
        report = self.report(now=1100)

        self.assertTrue(report["recommendations"])

    def test_bounded_recommendations(self):
        self.evidence["recommendations"] = ["x" * 1000] * 100

        recommendations = self.report()["recommendations"]

        self.assertEqual(len(recommendations), 32)
        self.assertEqual(len(recommendations[0]), 512)

    def test_unrecognized_status(self):
        self.evidence["status"] = "invalid"
        self.assertEqual(self.report()["status"], "unknown")


if __name__ == "__main__":
    unittest.main()
