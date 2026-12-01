import sys
import unittest

from pathlib import Path
from unittest.mock import patch

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1]
        / "src/infrastructure_ha_monitor"),
)

from official_wan import collect_official_wan, get_json


class OfficialWANTests(unittest.TestCase):

    def payload(self):
        return {
            "freshness": "fresh",
            "state_age_seconds": 10,
            "primary_interface": "eth0",
            "backup_interface": "wlan0",
            "current_wan": "primary",
            "interfaces": {
                "eth0": {"score": None, "quality_score": 99},
                "wlan0": {},
            },
        }

    def collect(self, payload):
        with patch("official_wan.get_json", return_value=payload):
            return collect_official_wan()

    def test_primary(self):
        self.assertEqual(
            self.collect(self.payload())["active_interface"],
            "eth0",
        )

    def test_backup(self):
        data = self.payload()
        data["current_wan"] = "backup"
        self.assertEqual(
            self.collect(data)["active_interface"], "wlan0"
        )

    def test_unknown_scores(self):
        result = self.collect(self.payload())
        self.assertIsNone(result["primary_score"])
        self.assertIsNone(result["backup_score"])

    def test_zero_score(self):
        data = self.payload()
        data["interfaces"]["eth0"]["score"] = 0
        self.assertEqual(self.collect(data)["primary_score"], 0)

    def test_stale(self):
        data = self.payload()
        data["freshness"] = "stale"
        result = self.collect(data)
        self.assertEqual(result["status"], "stale")
        self.assertIsNone(result["active_interface"])

    def test_missing(self):
        data = self.payload()
        data["freshness"] = "missing"
        self.assertEqual(self.collect(data)["status"], "unavailable")

    def test_invalid_interfaces(self):
        data = self.payload()
        data["backup_interface"] = "eth0"
        self.assertEqual(self.collect(data)["status"], "invalid")

    def test_unavailable(self):
        with patch("official_wan.get_json", side_effect=OSError):
            self.assertEqual(
                collect_official_wan()["status"], "unavailable"
            )

    def test_invalid_score(self):
        data = self.payload()
        data["interfaces"]["eth0"]["score"] = 150
        self.assertIsNone(self.collect(data)["primary_score"])

    def test_invalid_age(self):
        data = self.payload()
        data["state_age_seconds"] = -1
        self.assertEqual(self.collect(data)["status"], "unavailable")

    def test_age_limit(self):
        data = self.payload()
        data["state_age_seconds"] = 300
        self.assertEqual(self.collect(data)["status"], "stale")

    def test_mutation_endpoint(self):
        with self.assertRaises(ValueError):
            get_json("/api/force-failover")
