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

from discovery_layout import (
    apply_layout,
    device_group,
    sensor_level,
    validate_level,
)


class DiscoveryLayoutTests(unittest.TestCase):

    def payload(self):
        return {
            "name": "Test Sensor",
            "unique_id": "existing_unique_id",
            "state_topic": "existing/state/topic",
            "availability_topic": "existing/availability",
            "device": {
                "identifiers": ["existing_device"],
                "manufacturer": "Infrastructure HA Monitor",
            },
        }

    def apply(self, device, key,
              level="advanced", component="sensor",
              node="pi1"):
        return apply_layout(
            self.payload(),
            node,
            "Test Node",
            device,
            key,
            component,
            level,
        )

    def test_grouping(self):
        cases = {
            "Docker cloudflared": "cloudflared",
            "SSL example.com": "example.com",
            "ICMP Gateway": "Network",
            "DNS": "Network",
            "Network Resilience History":
                "Network Resilience",
            "Dynamic Cloudflare Edges":
                "Cloudflare Edge",
            "Host Diagnostics":
                "System Diagnostics",
            "Filesystem /": "Filesystem /",
        }

        for device, expected in cases.items():
            with self.subTest(device=device):
                self.assertEqual(
                    device_group(device), expected
                )

    def test_identity_preserved(self):
        original = self.payload()
        updated = self.apply(
            "Docker cloudflared", "running"
        )

        for key in (
            "unique_id",
            "state_topic",
            "availability_topic",
        ):
            self.assertEqual(
                updated[key], original[key]
            )

    def test_parent(self):
        result = self.apply("DNS", "online")

        self.assertEqual(
            result["device"]["via_device"],
            "pi1_infrastructure",
        )
        self.assertEqual(
            result["device"]["identifiers"],
            ["pi1_network"],
        )

    def test_root_has_no_parent(self):
        result = self.apply(
            "Infrastructure", "status"
        )

        self.assertNotIn(
            "via_device", result["device"]
        )

    def test_detail_levels(self):
        for level in ("basic", "standard", "advanced"):
            result = self.apply(
                "example.com", "online",
                level, "binary_sensor"
            )
            self.assertTrue(
                result["enabled_by_default"]
            )

        self.assertFalse(
            self.apply(
                "example.com", "response_time", "basic"
            )["enabled_by_default"]
        )

        self.assertTrue(
            self.apply(
                "example.com", "response_time", "standard"
            )["enabled_by_default"]
        )

        self.assertFalse(
            self.apply(
                "Infrastructure", "raw_status", "standard"
            )["enabled_by_default"]
        )

    def test_edge_details(self):
        self.assertEqual(
            sensor_level(
                "Cloudflare Edge",
                "198_41_192_27_online",
                "binary_sensor",
            ),
            "advanced",
        )

    def test_diagnostics(self):
        result = self.apply(
            "Infrastructure", "raw_status"
        )

        self.assertEqual(
            result["entity_category"], "diagnostic"
        )

    def test_multi_node_isolation(self):
        first = self.apply(
            "DNS", "online", node="pi1"
        )
        second = self.apply(
            "DNS", "online", node="pi2"
        )

        self.assertNotEqual(
            first["device"]["identifiers"],
            second["device"]["identifiers"],
        )

    def test_invalid_level(self):
        with self.assertRaises(ValueError):
            validate_level("invalid")


if __name__ == "__main__":
    unittest.main()
