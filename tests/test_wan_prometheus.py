import os
import sys
import time
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1]
        / "src/infrastructure_ha_monitor"),
)

from wan_prometheus import (
    collect_wan_prometheus, parse_metrics, WAN_METRICS
)


class PrometheusTests(unittest.TestCase):

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

        self.wan = self.root / "wan_quality.prom"
        self.dns = self.root / "dns_performance.prom"

        self.wan.write_text(
            'wan_quality_score{interface="eth0"} 99\n'
            'wan_packet_loss_percent{interface="eth0"} 0\n'
            'wan_gateway_reachable{interface="eth0"} 1\n'
            'wan_latency_milliseconds{interface="eth0",type="primary"} 13.662\n'
        )

        self.dns.write_text(
            'dns_quality_score{interface="eth0"} 100\n'
        )

        self.state = {
            "status": "online",
            "primary_interface": "eth0",
            "backup_interface": "wlan0",
        }

    def collect(self):
        with patch(
            "wan_prometheus.collect_official_wan",
            return_value=self.state,
        ):
            return collect_wan_prometheus(self.root)

    def test_quality(self):
        self.assertEqual(self.collect()["primary_quality_score"], 99)

    def test_zero_loss(self):
        self.assertEqual(self.collect()["primary_packet_loss"], 0)

    def test_unknown_backup(self):
        self.assertIsNone(self.collect()["backup_quality_score"])

    def test_gateway(self):
        self.assertEqual(self.collect()["primary_gateway_reachable"], "yes")

    def test_dns(self):
        self.assertEqual(self.collect()["primary_dns_score"], 100)

    def test_stale(self):
        old = time.time() - 600
        os.utime(self.wan, (old, old))
        self.assertIsNone(self.collect()["primary_quality_score"])

    def test_missing_dns(self):
        self.dns.unlink()
        self.assertEqual(self.collect()["status"], "partial")

    def test_api_unavailable(self):
        self.state["status"] = "unavailable"
        self.assertEqual(self.collect()["status"], "wan_state_unavailable")

    def test_invalid_values(self):
        for value in ("NaN", "+Inf", "-1", "101"):
            with self.subTest(value=value):
                self.assertEqual(
                    parse_metrics(
                        'wan_quality_score{interface="eth0"} ' + value,
                        WAN_METRICS,
                    ),
                    {},
                )

    def test_duplicate(self):
        text = (
            'wan_quality_score{interface="eth0"} 99\n'
            'wan_quality_score{interface="eth0"} 42'
        )
        self.assertEqual(parse_metrics(text, WAN_METRICS), {})

    def test_timeout_sentinel(self):
        self.assertEqual(
            parse_metrics(
                'wan_dns_time_milliseconds{interface="eth0"} 999',
                WAN_METRICS,
            ),
            {},
        )

    def test_role_mapping(self):
        self.state["primary_interface"] = "wlan0"
        self.state["backup_interface"] = "eth0"
        self.assertEqual(self.collect()["backup_quality_score"], 99)

    def test_unrelated_interface(self):
        self.wan.write_text(
            'wan_quality_score{interface="eth99"} 100\n'
        )
        self.assertEqual(self.collect()["status"], "partial")
        self.assertIsNone(self.collect()["primary_quality_score"])
