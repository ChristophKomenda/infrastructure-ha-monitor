"""Supplemental infrastructure evidence regression tests."""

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

from extended_evidence import (
    MAX_ITEMS,
    collect_evidence,
)
from multi_host import inspect_host


class ExtendedEvidenceTests(unittest.TestCase):

    def report(self, name, values):
        return collect_evidence({name: values})[0]

    def test_docker_running(self):
        report = self.report("docker_test", {
            "running": True,
            "oom_killed": False,
        })
        self.assertEqual(report["status"], "healthy")

    def test_docker_stopped(self):
        report = self.report("docker_test", {
            "running": False,
        })
        self.assertEqual(report["status"], "critical")

    def test_docker_oom(self):
        report = self.report("docker_test", {
            "running": True,
            "oom_killed": True,
        })
        self.assertEqual(report["status"], "degraded")

    def test_docker_unknown(self):
        report = self.report("docker_test", {})
        self.assertEqual(report["status"], "unknown")

    def test_restart_count(self):
        report = self.report("docker_test", {
            "restart_count": 8,
        })
        self.assertEqual(
            report["measurements"]["restart_count"], 8
        )

    def test_invalid_restart_count(self):
        report = self.report("docker_test", {
            "restart_count": -1,
        })
        self.assertIsNone(
            report["measurements"]["restart_count"]
        )

    def test_website_healthy(self):
        report = self.report("website", {
            "online": True,
            "http_code": 200,
        })
        self.assertEqual(report["status"], "healthy")

    def test_website_offline(self):
        report = self.report("website", {
            "online": False,
            "http_code": None,
        })
        self.assertEqual(report["status"], "critical")

    def test_website_http_error(self):
        report = self.report("website", {
            "online": True,
            "http_code": 503,
        })
        self.assertEqual(report["status"], "degraded")

    def test_invalid_http_code(self):
        report = self.report("website", {
            "online": True,
            "http_code": True,
        })
        self.assertIsNone(
            report["measurements"]["http_code"]
        )

    def test_tunnel_offline(self):
        report = self.report("tunnel", {
            "connections": 0,
            "health": "offline",
        })
        self.assertEqual(report["status"], "critical")

    def test_tunnel_degraded(self):
        report = self.report("tunnel", {
            "connections": 1,
            "health": "degraded",
        })
        self.assertEqual(report["status"], "degraded")

    def test_tunnel_unknown(self):
        report = self.report("tunnel", {
            "connections": None,
            "health": "unavailable",
        })
        self.assertEqual(report["status"], "unknown")

    def test_filesystem_warning(self):
        report = self.report("filesystem_root", {
            "mounted": True,
            "usage": 90,
        })
        self.assertEqual(report["status"], "degraded")

    def test_filesystem_critical(self):
        report = self.report("filesystem_root", {
            "mounted": True,
            "usage": 98,
        })
        self.assertEqual(report["status"], "critical")

    def test_filesystem_unmounted(self):
        report = self.report("filesystem_root", {
            "mounted": False,
        })
        self.assertEqual(report["status"], "critical")

    def test_filesystem_healthy(self):
        report = self.report("filesystem_root", {
            "mounted": True,
            "usage": 40,
        })
        self.assertEqual(report["status"], "healthy")

    def test_invalid_percentage(self):
        report = self.report("filesystem_root", {
            "usage": 1000,
        })
        self.assertIsNone(
            report["measurements"]["usage_percent"]
        )

    def test_tls_expiring(self):
        report = self.report("ssl_example", {
            "valid": True,
            "days_remaining": 7,
        })
        self.assertEqual(report["status"], "degraded")

    def test_tls_expired(self):
        report = self.report("ssl_example", {
            "valid": False,
            "days_remaining": -2,
        })
        self.assertEqual(report["status"], "critical")

    def test_tls_healthy(self):
        report = self.report("ssl_example", {
            "valid": True,
            "days_remaining": 60,
        })
        self.assertEqual(report["status"], "healthy")

    def test_tls_unknown(self):
        report = self.report("ssl_example", {})
        self.assertEqual(report["status"], "unknown")

    def test_hardware_warning(self):
        report = self.report("hardware_health", {
            "collection_ok": True,
            "hardware_warning": True,
        })
        self.assertEqual(report["status"], "degraded")

    def test_hardware_pressure(self):
        report = self.report("hardware_health", {
            "collection_ok": True,
            "memory_pressure": 30,
        })
        self.assertEqual(report["status"], "degraded")

    def test_failed_hardware_collection(self):
        report = self.report("hardware_health", {
            "collection_ok": False,
            "hardware_warning": True,
        })
        self.assertEqual(report["status"], "unknown")
        self.assertNotIn(
            "hardware_warning", report["measurements"]
        )

    def test_host_throttling(self):
        report = self.report("host_diagnostics", {
            "throttled": True,
        })
        self.assertEqual(report["status"], "degraded")

    def test_historical_flags_not_current(self):
        report = self.report("host_diagnostics", {
            "historical_throttled": True,
        })
        self.assertEqual(report["status"], "unknown")

    def test_unverified_measurement_freshness(self):
        report = self.report("docker_test", {})
        self.assertEqual(
            report["measurement_freshness"],
            "unverified",
        )

    def test_advisory_only(self):
        report = self.report("docker_test", {
            "running": False,
        })
        self.assertIs(report["advisory_only"], True)

    def test_no_root_cause_claim(self):
        report = self.report("docker_test", {})
        self.assertIs(
            report["root_cause_confirmed"], False
        )

    def test_private_fields_not_exported(self):
        report = self.report("docker_test", {
            "password": "private-value",
        })
        self.assertNotIn(
            "private-value", json.dumps(report)
        )

    def test_nonfinite_measurements(self):
        report = self.report("filesystem_root", {
            "usage": float("nan"),
            "free_gib": float("inf"),
        })
        json.dumps(report, allow_nan=False)
        self.assertIsNone(
            report["measurements"]["free_gib"]
        )

    def test_invalid_data(self):
        self.assertEqual(collect_evidence(None), [])

    def test_unknown_categories(self):
        self.assertEqual(
            collect_evidence({"other": {}}), []
        )

    def test_item_limit(self):
        data = {
            f"docker_{i}": {}
            for i in range(MAX_ITEMS + 10)
        }

        self.assertEqual(
            len(collect_evidence(data)), MAX_ITEMS
        )

    def test_deterministic_output(self):
        data = {
            "docker_b": {},
            "docker_a": {},
        }

        self.assertEqual(
            collect_evidence(data),
            collect_evidence(dict(reversed(list(data.items())))),
        )

    def test_input_not_modified(self):
        data = {"docker_a": {"running": True}}
        before = copy.deepcopy(data)

        collect_evidence(data)

        self.assertEqual(data, before)

    def snapshot(self):
        return {
            "schema_version": 1,
            "node_id": "host-a",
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
                "docker_example": {
                    "running": False,
                },
            },
        }

    def test_host_evidence_integration(self):
        report = inspect_host(
            "host-a", self.snapshot(), "online", 1005
        )

        self.assertEqual(
            report["extended_evidence"][0]["category"],
            "docker",
        )

    def test_advisory_does_not_change_classification(self):
        report = inspect_host(
            "host-a", self.snapshot(), "online", 1005
        )

        self.assertEqual(report["status"], "healthy")

        self.assertEqual(
            report["extended_evidence"][0]["status"],
            "critical",
        )

    def test_stale_host_no_extended_evidence(self):
        report = inspect_host(
            "host-a", self.snapshot(), "online", 1200
        )

        self.assertEqual(report["extended_evidence"], [])

    def test_offline_host_no_extended_evidence(self):
        report = inspect_host(
            "host-a", self.snapshot(), "offline", 1005
        )

        self.assertEqual(report["extended_evidence"], [])


if __name__ == "__main__":
    unittest.main()
