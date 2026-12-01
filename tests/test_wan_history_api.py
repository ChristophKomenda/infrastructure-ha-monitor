import sys
import unittest

from pathlib import Path
from unittest.mock import patch

sys.path.insert(
    0,
    str(Path(__file__).resolve().parents[1]
        / "src/infrastructure_ha_monitor"),
)

from wan_history_api import collect_wan_history_api


class WANHistoryTests(unittest.TestCase):

    def event(self, identity, duration, kind="failover"):
        return {
            "id": identity,
            "event_id": f"event-{identity}",
            "event_type": kind,
            "timestamp": "2026-11-30 14:22:40",
            "actual_failover_duration_ms": duration,
        }

    def collect(self, events):
        with patch(
            "wan_history_api.get_json",
            return_value={"count": len(events), "events": events},
        ):
            return collect_wan_history_api()

    def test_boundaries(self):
        for value in (0, 4999, 5000, 5001, 5999, 6000):
            with self.subTest(value=value):
                result = self.collect([self.event(1, value)])
                self.assertEqual(
                    result["sla_violations"], int(value > 5000)
                )

    def test_unknown(self):
        result = self.collect([self.event(1, None)])
        self.assertIsNone(result["sla_compliance"])
        self.assertEqual(result["unknown_durations"], 1)

    def test_zero(self):
        self.assertEqual(
            self.collect([self.event(1, 0)])["last_switch_duration"], 0
        )

    def test_mixed(self):
        result = self.collect([
            self.event(1, 100),
            self.event(2, 6000),
            self.event(3, None),
        ])
        self.assertEqual(result["sla_compliance"], 50)

    def test_empty(self):
        self.assertIsNone(self.collect([])["sla_compliance"])

    def test_latest(self):
        result = self.collect([
            self.event(1, 347),
            self.event(2, 171, "failback"),
        ])
        self.assertEqual(result["last_event_type"], "failback")

    def test_duplicate(self):
        result = self.collect([
            self.event(1, 100), self.event(1, 200)
        ])
        self.assertEqual(result["status"], "invalid")

    def test_invalid_duration(self):
        for value in (True, -1, "100", float("nan")):
            with self.subTest(value=value):
                self.assertIsNone(
                    self.collect([self.event(1, value)])[
                        "last_switch_duration"
                    ]
                )

    def test_unavailable(self):
        with patch("wan_history_api.get_json", side_effect=OSError):
            self.assertEqual(
                collect_wan_history_api()["status"], "unavailable"
            )

    def test_invalid_timestamp(self):
        event = self.event(1, 100)
        event["timestamp"] = "invalid"
        self.assertEqual(self.collect([event])["status"], "invalid")
