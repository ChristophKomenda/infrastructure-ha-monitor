import json
import sys
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch


sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
        / "src"
        / "infrastructure_ha_monitor"
    ),
)

from network_resilience import (
    FIELDS,
    collect_network_resilience,
)


class NetworkResilienceTests(unittest.TestCase):

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

        self.metrics = {
            "timestamp": time.time(),
            "primary_interface": "eth0",
            "backup_interface": "wlan0",
            "current_wan": "primary",
            "primary_score": 100,
            "backup_score": 80,
            "counters": {
                "primary": {
                    "failures": 0,
                    "recoveries": 2,
                },
                "backup": {
                    "failures": 1,
                    "recoveries": 1,
                },
            },
        }

        self.write_metrics()

        (self.root / "active_wan").write_text(
            "eth0\n"
        )

    def write_metrics(self):
        (self.root / "connection_metrics").write_text(
            json.dumps(self.metrics)
        )

    def collect(self):
        return collect_network_resilience(self.root)

    def test_primary(self):
        data = self.collect()
        self.assertEqual(data["status"], "online")
        self.assertEqual(data["wan_role"], "primary")
        self.assertEqual(data["active_interface"], "eth0")
        self.assertEqual(data["primary_score"], 100)
        self.assertEqual(data["primary_failures"], 0)

    def test_backup(self):
        (self.root / "active_wan").write_text("wlan0")
        data = self.collect()
        self.assertEqual(data["wan_role"], "backup")
        self.assertEqual(data["active_interface"], "wlan0")

    def test_missing_metrics(self):
        (self.root / "connection_metrics").unlink()
        data = self.collect()
        self.assertEqual(data["status"], "unavailable")
        self.assertEqual(set(data), set(FIELDS))

    def test_stale_metrics(self):
        self.metrics["timestamp"] -= 300
        self.write_metrics()
        data = self.collect()
        self.assertEqual(data["status"], "stale")
        self.assertIsNone(data["active_interface"])

    def test_invalid_json(self):
        (self.root / "connection_metrics").write_text(
            "{invalid"
        )
        self.assertEqual(
            self.collect()["status"], "invalid"
        )

    def test_unknown_interface(self):
        (self.root / "active_wan").write_text("eth99")
        self.assertEqual(
            self.collect()["status"], "unknown_wan"
        )

    def test_invalid_score(self):
        self.metrics["primary_score"] = 150
        self.metrics["backup_score"] = True
        self.write_metrics()

        data = self.collect()

        self.assertIsNone(data["primary_score"])
        self.assertIsNone(data["backup_score"])

    def test_event_id(self):
        (self.root / "last_failover_id").write_text(
            "event-example"
        )
        self.assertEqual(
            self.collect()["last_failover_id"],
            "event-example",
        )

    def test_future_timestamp(self):
        self.metrics["timestamp"] += 300
        self.write_metrics()
        self.assertEqual(
            self.collect()["status"],
            "invalid_timestamp",
        )

    def test_missing_counters(self):
        self.metrics.pop("counters")
        self.write_metrics()

        self.assertIsNone(
            self.collect()["primary_failures"]
        )

    def test_permission_denied(self):
        with patch.object(
            Path, "open", side_effect=PermissionError
        ):
            self.assertEqual(
                self.collect()["status"],
                "permission_denied",
            )

    def test_invalid_counter(self):
        self.metrics["counters"]["primary"][
            "failures"
        ] = -1
        self.write_metrics()

        self.assertIsNone(
            self.collect()["primary_failures"]
        )

    def test_non_object_payload(self):
        (self.root / "connection_metrics").write_text(
            "[]"
        )
        self.assertEqual(
            self.collect()["status"], "invalid"
        )

    def test_missing_active_wan(self):
        (self.root / "active_wan").unlink()
        self.assertEqual(
            self.collect()["status"], "unknown_wan"
        )

    def test_duplicate_interfaces(self):
        self.metrics["backup_interface"] = "eth0"
        self.write_metrics()

        self.assertEqual(
            self.collect()["status"], "invalid"
        )

    def test_oversized_payload(self):
        (self.root / "connection_metrics").write_text(
            "x" * 70000
        )

        self.assertEqual(
            self.collect()["status"], "invalid"
        )

    def test_zero_scores(self):
        self.metrics["primary_score"] = 0
        self.metrics["backup_score"] = 0
        self.write_metrics()

        data = self.collect()

        self.assertEqual(data["primary_score"], 0)
        self.assertEqual(data["backup_score"], 0)

    def test_non_finite_scores(self):
        self.metrics["primary_score"] = float("nan")
        self.metrics["backup_score"] = float("inf")
        self.write_metrics()

        data = self.collect()

        self.assertIsNone(data["primary_score"])
        self.assertIsNone(data["backup_score"])


if __name__ == "__main__":
    unittest.main()
