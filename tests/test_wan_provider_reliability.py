import http.client
import sys
import time
import unittest

from pathlib import Path
from unittest.mock import patch

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1]
        / "src/infrastructure_ha_monitor"),
)

from official_wan import collect_official_wan
from network_resilience import FIELDS
from extended_monitor import ExtendedMonitor
from wan_provider_health import collect_wan_provider_health


class ReliabilityTests(unittest.TestCase):

    def state(self):
        return {
            "timestamp": time.time(),
            "freshness": "fresh",
            "state_age_seconds": 10,
            "primary_interface": "eth0",
            "backup_interface": "wlan0",
            "current_wan": "primary",
            "interfaces": {},
        }

    def test_field_compatibility(self):
        with patch("official_wan.get_json", return_value=self.state()):
            self.assertEqual(set(collect_official_wan()), set(FIELDS))

    def test_future_timestamp(self):
        state = self.state()
        state["timestamp"] += 300

        with patch("official_wan.get_json", return_value=state):
            self.assertEqual(
                collect_official_wan()["status"], "invalid_timestamp"
            )

    def test_old_timestamp(self):
        state = self.state()
        state["timestamp"] -= 300

        with patch("official_wan.get_json", return_value=state):
            self.assertEqual(
                collect_official_wan()["status"], "stale"
            )

    def test_incomplete_response(self):
        with patch(
            "official_wan.get_json",
            side_effect=http.client.IncompleteRead(b""),
        ):
            self.assertEqual(
                collect_official_wan()["status"], "unavailable"
            )

    def test_health(self):
        with patch(
            "wan_provider_health.get_json",
            return_value={
                "status": "ok",
                "freshness": "fresh",
                "state_age_seconds": 10,
                "prom_age_seconds": 13,
            },
        ):
            self.assertEqual(
                collect_wan_provider_health()["prometheus_age"], 13
            )

    def test_health_unavailable(self):
        with patch("wan_provider_health.get_json", side_effect=OSError):
            self.assertEqual(
                collect_wan_provider_health()["status"], "unavailable"
            )

    def test_health_invalid(self):
        with patch(
            "wan_provider_health.get_json",
            return_value={"status": "unexpected"},
        ):
            self.assertEqual(
                collect_wan_provider_health()["status"], "invalid"
            )

    def test_legacy_registration(self):
        monitor = ExtendedMonitor({
            "gateway": "192.0.2.1",
            "network_resilience": {"enabled": True},
        })

        tasks = {task[0]: task for task in monitor.tasks()}

        self.assertEqual(
            tasks["Network Resilience"][1].__name__,
            "collect_network_resilience",
        )
        self.assertNotIn("WAN Provider Health", tasks)

    def test_official_registration(self):
        monitor = ExtendedMonitor({
            "gateway": "192.0.2.1",
            "network_resilience": {
                "enabled": True,
                "provider": "official",
            },
        })

        tasks = {task[0]: task for task in monitor.tasks()}

        self.assertEqual(
            tasks["Network Resilience"][1].__name__,
            "collect_official_wan",
        )
        self.assertEqual(tasks["Network Resilience"][4], FIELDS)
        self.assertIn("WAN Provider Health", tasks)
