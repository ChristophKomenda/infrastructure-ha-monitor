import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
        / "src"
        / "infrastructure_ha_monitor"
    ),
)

from extended_monitor import ExtendedMonitor
from network_resilience import FIELDS


class NetworkResilienceIntegrationTests(unittest.TestCase):

    def config(self, enabled=False):
        return {
            "gateway": "192.168.1.1",
            "mounts": [],
            "tunnels": [],
            "websites": [],
            "dynamic_edges": False,
            "network_resilience": {
                "enabled": enabled,
            },
        }

    def test_disabled_by_default(self):
        config = self.config()
        config.pop("network_resilience")

        monitor = ExtendedMonitor(config)

        devices = [
            task[0] for task in monitor.tasks()
        ]

        self.assertNotIn(
            "Network Resilience", devices
        )

    def test_enabled(self):
        monitor = ExtendedMonitor(
            self.config(enabled=True)
        )

        tasks = [
            task for task in monitor.tasks()
            if task[0] == "Network Resilience"
        ]

        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0][4], FIELDS)

    def test_mqtt_discovery_registration(self):
        monitor = ExtendedMonitor(
            self.config(enabled=True)
        )

        discovery = Mock()

        monitor.register(discovery)

        calls = [
            call for call in discovery.call_args_list
            if call.args[0] == "Network Resilience"
        ]

        self.assertEqual(len(calls), 13)

        self.assertEqual(
            {call.args[1] for call in calls},
            set(FIELDS),
        )
