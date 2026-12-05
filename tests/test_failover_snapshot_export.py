import importlib.util
import os
import sqlite3
from contextlib import closing
import time
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

# Allow independent execution of this test module.
import sys as _sys
from pathlib import Path as _Path

_sys.path.insert(
    0,
    str(
        _Path(__file__).resolve().parents[1]
        / "src"
        / "infrastructure_ha_monitor"
    ),
)

from network_resilience_history import (
    collect_network_history,
)

ROOT = Path(__file__).resolve().parents[1]

spec = importlib.util.spec_from_file_location(
    "export_failover_snapshot",
    ROOT / "scripts/export_failover_snapshot.py",
)

exporter = importlib.util.module_from_spec(spec)
spec.loader.exec_module(exporter)


class SnapshotExportTests(unittest.TestCase):

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.root = Path(self.temp.name)
        self.source = self.root / "source.db"
        self.target = self.root / "snapshot.db"

        self.conn = sqlite3.connect(self.source)
        self.addCleanup(self.conn.close)

        self.conn.execute(
            "PRAGMA journal_mode=WAL"
        )

        self.conn.execute(
            "CREATE TABLE samples (value INTEGER)"
        )

        self.conn.execute(
            "INSERT INTO samples VALUES (42)"
        )

        self.conn.commit()

    def export(self):
        with patch.object(
            exporter, "SOURCE", self.source
        ), patch.object(
            exporter, "TARGET", self.target
        ):
            exporter.export_snapshot()

    def test_wal_snapshot(self):
        self.export()

        with closing(sqlite3.connect(self.target)) as conn:
            self.assertEqual(
                conn.execute(
                    "SELECT value FROM samples"
                ).fetchone()[0],
                42,
            )

    def test_snapshot_journal_mode(self):
        self.export()

        with closing(sqlite3.connect(self.target)) as conn:
            self.assertEqual(
                conn.execute(
                    "PRAGMA journal_mode"
                ).fetchone()[0],
                "delete",
            )

    def test_snapshot_replacement(self):
        self.export()

        self.conn.execute(
            "INSERT INTO samples VALUES (43)"
        )

        self.conn.commit()
        self.export()

        with closing(sqlite3.connect(self.target)) as conn:
            self.assertEqual(
                conn.execute(
                    "SELECT COUNT(*) FROM samples"
                ).fetchone()[0],
                2,
            )

    def test_missing_source_preserves_snapshot(self):
        self.export()
        before = self.target.read_bytes()

        with patch.object(
            exporter,
            "SOURCE",
            self.root / "missing.db",
        ), patch.object(
            exporter, "TARGET", self.target
        ):
            with self.assertRaises(FileNotFoundError):
                exporter.export_snapshot()

        self.assertEqual(
            before, self.target.read_bytes()
        )

    def test_stale_snapshot(self):
        self.export()

        old = time.time() - 600
        os.utime(self.target, (old, old))

        data = collect_network_history(
            database=self.target,
            state_dir=self.root,
            max_snapshot_age=120,
        )

        self.assertEqual(
            data["database_status"],
            "stale_snapshot",
        )

        self.assertGreater(
            data["snapshot_age"], 120
        )

    def test_future_snapshot(self):
        self.export()

        future = time.time() + 600

        os.utime(self.target, (future, future))

        data = collect_network_history(
            database=self.target,
            state_dir=self.root,
            max_snapshot_age=120,
        )

        self.assertEqual(
            data["database_status"],
            "invalid_snapshot_timestamp",
        )
