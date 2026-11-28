import json
import sqlite3
import time
import unittest

from datetime import datetime, timezone, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from network_resilience_history import (
    collect_network_history,
    FIELDS,
    numeric,
    age_seconds,
)


class NetworkHistoryTests(unittest.TestCase):

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.db = self.root / "metrics.db"

        self.conn = sqlite3.connect(self.db)
        self.addCleanup(self.conn.close)

        self.conn.executescript("""
            CREATE TABLE metrics_summary (
                timestamp TEXT
            );

            CREATE TABLE failover_events (
                id INTEGER PRIMARY KEY,
                timestamp TEXT,
                event_type TEXT,
                actual_failover_duration_ms INTEGER
            );

            CREATE TABLE wan_quality_metrics (
                id INTEGER PRIMARY KEY,
                timestamp TEXT,
                interface TEXT,
                latency_ms REAL,
                packet_loss_pct REAL,
                jitter_ms REAL,
                gateway_latency_ms REAL,
                gateway_reachable INTEGER,
                overall_score INTEGER
            );

            CREATE TABLE dns_performance_metrics (
                id INTEGER PRIMARY KEY,
                timestamp TEXT,
                interface TEXT,
                success_rate_pct REAL,
                dns_quality_score INTEGER,
                timeouts INTEGER,
                servfails INTEGER,
                google_dns_time_ms INTEGER,
                cloudflare_dns_time_ms INTEGER,
                isp_dns_time_ms INTEGER
            );
        """)

        (self.root / "connection_metrics").write_text(
            json.dumps({
                "timestamp": time.time(),
                "primary_interface": "eth0",
                "backup_interface": "wlan0",
            })
        )

    def collect(self):
        self.conn.commit()

        return collect_network_history(
            self.db,
            self.root,
        )

    def insert_quality(self, timestamp=None):
        timestamp = timestamp or (
            datetime.now().isoformat()
        )

        self.conn.execute(
            "INSERT INTO wan_quality_metrics "
            "VALUES (1, ?, 'eth0', "
            "18.5, 0, 2.3, 1.1, 1, 100)",
            (timestamp,),
        )

    def insert_dns(self):
        timestamp = datetime.now(
            timezone.utc
        ).replace(tzinfo=None).isoformat()

        self.conn.execute(
            "INSERT INTO dns_performance_metrics "
            "VALUES (1, ?, 'eth0', "
            "100, 100, 0, 0, 69, 65, 999)",
            (timestamp,),
        )

    def test_empty_database(self):
        data = self.collect()

        self.assertEqual(
            data["database_status"], "online"
        )

        self.assertEqual(
            data["recorded_failovers"], 0
        )

        self.assertIsNone(
            data["primary_latency"]
        )

    def test_missing_database(self):
        data = collect_network_history(
            self.root / "missing.db",
            self.root,
        )

        self.assertEqual(
            data["database_status"], "unavailable"
        )

    def test_quality_values(self):
        self.insert_quality()
        data = self.collect()

        self.assertEqual(
            data["primary_latency"], 18.5
        )

        self.assertEqual(
            data["primary_packet_loss"], 0
        )

        self.assertEqual(
            data["primary_gateway_reachable"], "yes"
        )

        self.assertIsNone(
            data["backup_latency"]
        )

    def test_stale_quality(self):
        timestamp = (
            datetime.now() - timedelta(hours=1)
        ).isoformat()

        self.insert_quality(timestamp)

        self.assertIsNone(
            self.collect()["primary_latency"]
        )

    def test_dns_values(self):
        self.insert_dns()
        data = self.collect()

        self.assertEqual(
            data["primary_dns_success"], 100
        )

        self.assertEqual(
            data["primary_google_dns"], 69
        )

        self.assertIsNone(
            data["primary_isp_dns"]
        )

    def test_failover_events(self):
        self.conn.execute(
            "INSERT INTO failover_events "
            "VALUES (1, '2026-11-28 18:00:00', "
            "'failover', 2300)"
        )

        data = self.collect()

        self.assertEqual(
            data["recorded_failovers"], 1
        )

        self.assertEqual(
            data["recorded_failbacks"], 0
        )

        self.assertEqual(
            data["last_switch_duration"], 2300
        )

    def test_invalid_database(self):
        path = self.root / "invalid.db"
        path.write_text("invalid SQLite file")

        data = collect_network_history(
            path, self.root
        )

        self.assertEqual(
            data["database_status"],
            "database_error",
        )

    def test_output_fields(self):
        self.assertEqual(
            set(self.collect()), set(FIELDS)
        )

    def test_numeric_sentinels(self):
        self.assertIsNone(
            numeric(999, sentinel=999)
        )

        self.assertIsNone(
            numeric(999.99, sentinel=999.99)
        )

        self.assertEqual(numeric(0), 0)

        self.assertIsNone(numeric(True))

    def test_invalid_timestamp(self):
        self.assertIsNone(
            age_seconds("invalid")
        )

    def test_stale_interface_snapshot(self):
        self.insert_quality()

        (self.root / "connection_metrics").write_text(
            json.dumps({
                "timestamp": time.time() - 600,
                "primary_interface": "eth0",
                "backup_interface": "wlan0",
            })
        )

        self.assertIsNone(
            self.collect()["primary_latency"]
        )

    def test_read_only(self):
        self.conn.commit()
        before = self.db.read_bytes()

        self.collect()

        self.assertEqual(
            before, self.db.read_bytes()
        )
